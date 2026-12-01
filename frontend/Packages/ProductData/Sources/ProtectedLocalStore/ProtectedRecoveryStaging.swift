import Darwin
import Foundation
import Synchronization

/// Errors contain no paths, staged bytes, or underlying filesystem diagnostics.
public enum RecoveryStagingError: Error, Equatable, Sendable {
    case unavailable, busy, invalidState, unsupportedVersion
}

private enum StagingProtection: Sendable {
    case platform
    #if DEBUG
    case synthetic(@Sendable (URL) throws -> Void)
    #endif
}

#if DEBUG
private enum StageLeaseLifetime {
    private static let descriptors = Mutex<[Int32]>([])
    static func retain(_ descriptor: Int32) { descriptors.withLock { $0.append(descriptor) } }
}
public enum SyntheticStageFailure: Sendable {
    case afterDirectory, afterLock, afterMarker, afterPayload, afterCompletion
}
public enum SyntheticCleanupFailure: Sendable { case afterFirstUnlink, afterPayloadUnlink }
#endif

/// A protected staging-root scaffold. No release API copies or deletes recovery
/// contents; real health-data lifecycle and retention require a separate design.
public struct ProtectedRecoveryStaging: Sendable {
    private let root: URL
    private let protection: StagingProtection

    /// Uses only the application's private Application Support directory.
    public init() throws {
        #if os(iOS)
        do {
            let home = URL(fileURLWithPath: NSHomeDirectory(), isDirectory: true).resolvingSymlinksInPath()
            let support = try FileManager.default.url(for: .applicationSupportDirectory, in: .userDomainMask,
                                                      appropriateFor: nil, create: true).resolvingSymlinksInPath()
            guard support.pathComponents == home.appendingPathComponent("Library/Application Support", isDirectory: true).pathComponents else {
                throw RecoveryStagingError.invalidState
            }
            root = support.appendingPathComponent("RecoveryStaging", isDirectory: true)
            protection = .platform
        } catch let error as RecoveryStagingError { throw error }
        catch { throw RecoveryStagingError.unavailable }
        #else
        throw RecoveryStagingError.unavailable
        #endif
    }

    #if DEBUG
    /// Protection injection is limited to synthetic descendants of the process
    /// temporary directory. File types, links and backup exclusion remain checked.
    public init(syntheticRoot: URL, protectionCheck: @escaping @Sendable (URL) throws -> Void) throws {
        let base = URL(fileURLWithPath: NSTemporaryDirectory(), isDirectory: true).standardizedFileURL
        let candidate = syntheticRoot.standardizedFileURL
        guard candidate.pathComponents.count > base.pathComponents.count,
              Array(candidate.pathComponents.prefix(base.pathComponents.count)) == base.pathComponents else {
            throw RecoveryStagingError.invalidState
        }
        var current = base
        for component in candidate.pathComponents.dropFirst(base.pathComponents.count).dropLast() {
            current.appendPathComponent(component, isDirectory: true)
            var info = stat()
            guard lstat(current.path, &info) == 0, (info.st_mode & S_IFMT) == S_IFDIR else {
                throw RecoveryStagingError.invalidState
            }
        }
        root = candidate
        protection = .synthetic(protectionCheck)
    }

    public init(syntheticRootWithPlatformVerifier syntheticRoot: URL) throws {
        try self.init(syntheticRoot: syntheticRoot, protectionCheck: { _ in })
        self = ProtectedRecoveryStaging(root: root, protection: .platform)
    }

    private init(root: URL, protection: StagingProtection) { self.root = root; self.protection = protection }
    #endif

    /// Requires an explicitly new root; existing or partially created roots are
    /// never adopted or overwritten.
    public func createFreshRoot() throws {
        do {
            guard mkdir(root.path, 0o700) == 0 else {
                throw errno == EEXIST ? RecoveryStagingError.invalidState : RecoveryStagingError.unavailable
            }
            try FileManager.default.setAttributes([.protectionKey: FileProtectionType.complete,
                                                   .posixPermissions: 0o700], ofItemAtPath: root.path)
            try Self.exclude(root)
            try verify(root, isDirectory: true)
            try syncDirectory(root.deletingLastPathComponent())
            try createFile(root.appendingPathComponent(Self.rootLock), bytes: Data())
            let lock = try acquire(root.appendingPathComponent(Self.rootLock))
            defer { _ = flock(lock, LOCK_UN); _ = Darwin.close(lock) }
            guard try names(root) == [Self.rootLock] else { throw RecoveryStagingError.invalidState }
            try createFile(root.appendingPathComponent(Self.rootVersion), bytes: Self.rootBytes)
            try verifyRoot()
        } catch let error as RecoveryStagingError { throw error }
        catch { throw RecoveryStagingError.unavailable }
    }

    /// Verifies but never creates or repairs an existing root.
    public func openExistingRoot() throws {
        do {
            let lock = try lockRoot()
            defer { _ = flock(lock, LOCK_UN); _ = Darwin.close(lock) }
            try verifyRoot()
        } catch let error as RecoveryStagingError { throw error }
        catch { throw RecoveryStagingError.unavailable }
    }

    #if DEBUG
    /// Only the constant synthetic fixture may be staged. The lease remains
    /// held until process exit, even if initialization fails after acquisition.
    public func createSyntheticStage(injecting failure: SyntheticStageFailure? = nil) throws -> UUID {
        do {
            let rootLock = try lockRoot()
            defer { _ = flock(rootLock, LOCK_UN); _ = Darwin.close(rootLock) }
            try verifyRoot()
            let id = UUID()
            let directory = root.appendingPathComponent(Self.stageName(id), isDirectory: true)
            guard mkdir(directory.path, 0o700) == 0 else { throw RecoveryStagingError.unavailable }
            try FileManager.default.setAttributes([.protectionKey: FileProtectionType.complete,
                                                   .posixPermissions: 0o700], ofItemAtPath: directory.path)
            try Self.exclude(directory)
            try verify(directory, isDirectory: true)
            try syncDirectory(root)
            if failure == .afterDirectory { throw RecoveryStagingError.unavailable }
            let lockURL = directory.appendingPathComponent(Self.stageLock)
            try createFile(lockURL, bytes: Data())
            let stageLock = try acquire(lockURL)
            StageLeaseLifetime.retain(stageLock)
            if failure == .afterLock { throw RecoveryStagingError.unavailable }
            try createFile(directory.appendingPathComponent(Self.stageVersion), bytes: Self.marker(id))
            if failure == .afterMarker { throw RecoveryStagingError.unavailable }
            try createFile(directory.appendingPathComponent(Self.payloadName), bytes: Self.syntheticPayload)
            if failure == .afterPayload { throw RecoveryStagingError.unavailable }
            try createFile(directory.appendingPathComponent(Self.completeName), bytes: Self.completeBytes)
            if failure == .afterCompletion { throw RecoveryStagingError.unavailable }
            try verifyStage(directory, id: id)
            return id
        } catch let error as RecoveryStagingError { throw error }
        catch { throw RecoveryStagingError.unavailable }
    }

    /// Removes only the exact, complete, locally generated constant fixture;
    /// it cannot remove an arbitrary recovery copy. Process-lifetime leases
    /// make same-process cleanup intentionally unavailable.
    public func cleanupSyntheticStage(id: UUID, injecting failure: SyntheticCleanupFailure? = nil) throws {
        do {
            let rootLock = try lockRoot()
            defer { _ = flock(rootLock, LOCK_UN); _ = Darwin.close(rootLock) }
            try verifyRoot()
            let directory = root.appendingPathComponent(Self.stageName(id), isDirectory: true)
            try verify(directory, isDirectory: true)
            let lease = try acquire(directory.appendingPathComponent(Self.stageLock))
            defer { _ = flock(lease, LOCK_UN); _ = Darwin.close(lease) }
            try verifyStage(directory, id: id)
            // The root lock remains held until after the stage lock is unlinked,
            // preventing cooperating openers from acquiring a replacement lock.
            let directoryFD = Darwin.open(directory.path, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
            guard directoryFD >= 0 else { throw RecoveryStagingError.unavailable }
            defer { _ = Darwin.close(directoryFD) }
            for (index, name) in [Self.completeName, Self.stageVersion, Self.payloadName, Self.stageLock].enumerated() {
                guard unlinkat(directoryFD, name, 0) == 0 else { throw RecoveryStagingError.unavailable }
                guard fsync(directoryFD) == 0 else { throw RecoveryStagingError.unavailable }
                if (index == 0 && failure == .afterFirstUnlink) || (index == 2 && failure == .afterPayloadUnlink) {
                    throw RecoveryStagingError.unavailable
                }
            }
            guard rmdir(directory.path) == 0 else { throw RecoveryStagingError.unavailable }
            try syncDirectory(root)
        } catch let error as RecoveryStagingError { throw error }
        catch { throw RecoveryStagingError.unavailable }
    }
    #endif
}

private extension ProtectedRecoveryStaging {
    static var rootLock: String { ".root.lock" }
    static var rootVersion: String { "root.version" }
    static var rootBytes: Data { Data("recovery-staging-root:1\n".utf8) }
    #if DEBUG
    static var stageLock: String { ".stage.lock" }
    static var stageVersion: String { "stage.version" }
    static var payloadName: String { "fixture.bin" }
    static var completeName: String { "complete.version" }
    static var syntheticPayload: Data { Data("fixed synthetic staging fixture v1\n".utf8) }
    static var completeBytes: Data { Data("synthetic-stage-complete:1\n".utf8) }
    static func stageName(_ id: UUID) -> String { "stage-" + id.uuidString.lowercased() }
    static func marker(_ id: UUID) -> Data { Data("synthetic-stage:1:\(id.uuidString.lowercased())\n".utf8) }
    #endif

    func names(_ directory: URL) throws -> Set<String> {
        Set(try FileManager.default.contentsOfDirectory(atPath: directory.path))
    }
    static func exclude(_ url: URL) throws {
        var mutable = url
        var values = URLResourceValues()
        values.isExcludedFromBackup = true
        try mutable.setResourceValues(values)
    }
    func syncDirectory(_ directory: URL) throws {
        let descriptor = Darwin.open(directory.path, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
        guard descriptor >= 0 else { throw RecoveryStagingError.unavailable }
        defer { _ = Darwin.close(descriptor) }
        guard fsync(descriptor) == 0 else { throw RecoveryStagingError.unavailable }
    }
    func verify(_ url: URL, isDirectory: Bool) throws {
        var info = stat()
        guard lstat(url.path, &info) == 0 else { throw RecoveryStagingError.unavailable }
        guard isDirectory ? (info.st_mode & S_IFMT) == S_IFDIR : ((info.st_mode & S_IFMT) == S_IFREG && info.st_nlink == 1) else {
            throw RecoveryStagingError.invalidState
        }
        var fresh = URL(fileURLWithPath: url.path, isDirectory: isDirectory)
        fresh.removeCachedResourceValue(forKey: .isExcludedFromBackupKey)
        guard try fresh.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup == true else {
            throw RecoveryStagingError.unavailable
        }
        switch protection {
        case .platform:
            let attributes = try FileManager.default.attributesOfItem(atPath: url.path)
            guard attributes[.protectionKey] as? FileProtectionType == .complete else { throw RecoveryStagingError.unavailable }
        #if DEBUG
        case .synthetic(let check): try check(url)
        #endif
        }
    }
    func createFile(_ url: URL, bytes: Data) throws {
        let descriptor = Darwin.open(url.path, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0o600)
        guard descriptor >= 0 else { throw RecoveryStagingError.unavailable }
        defer { _ = Darwin.close(descriptor) }
        try Self.exclude(url)
        try verify(url, isDirectory: false)
        try bytes.withUnsafeBytes { buffer in
            var offset = 0
            while offset < buffer.count {
                let written = Darwin.write(descriptor, buffer.baseAddress!.advanced(by: offset), buffer.count - offset)
                guard written > 0 else { throw RecoveryStagingError.unavailable }
                offset += written
            }
        }
        guard fsync(descriptor) == 0 else { throw RecoveryStagingError.unavailable }
        try verify(url, isDirectory: false)
        try syncDirectory(url.deletingLastPathComponent())
    }
    func acquire(_ url: URL) throws -> Int32 {
        try verify(url, isDirectory: false)
        let descriptor = Darwin.open(url.path, O_RDWR | O_NOFOLLOW | O_CLOEXEC)
        guard descriptor >= 0 else { throw RecoveryStagingError.unavailable }
        var info = stat()
        guard fstat(descriptor, &info) == 0, (info.st_mode & S_IFMT) == S_IFREG, info.st_nlink == 1 else {
            _ = Darwin.close(descriptor); throw RecoveryStagingError.invalidState
        }
        guard flock(descriptor, LOCK_EX | LOCK_NB) == 0 else {
            _ = Darwin.close(descriptor); throw RecoveryStagingError.busy
        }
        return descriptor
    }
    func readExact(_ url: URL, expected: Data) throws {
        try verify(url, isDirectory: false)
        let descriptor = Darwin.open(url.path, O_RDONLY | O_NOFOLLOW | O_CLOEXEC)
        guard descriptor >= 0 else { throw RecoveryStagingError.unavailable }
        defer { _ = Darwin.close(descriptor) }
        var info = stat()
        guard fstat(descriptor, &info) == 0, (info.st_mode & S_IFMT) == S_IFREG, info.st_nlink == 1,
              info.st_size == expected.count else { throw RecoveryStagingError.invalidState }
        var bytes = [UInt8](repeating: 0, count: expected.count + 1)
        let count = Darwin.read(descriptor, &bytes, bytes.count)
        guard count == expected.count, Data(bytes.prefix(count)) == expected else { throw RecoveryStagingError.invalidState }
    }
    func lockRoot() throws -> Int32 {
        try verify(root, isDirectory: true)
        return try acquire(root.appendingPathComponent(Self.rootLock))
    }
    func verifyRoot() throws {
        try verify(root, isDirectory: true)
        try verify(root.appendingPathComponent(Self.rootLock), isDirectory: false)
        let entries = try names(root)
        guard entries.contains(Self.rootLock), entries.contains(Self.rootVersion) else { throw RecoveryStagingError.invalidState }
        for name in entries where name != Self.rootLock && name != Self.rootVersion {
            guard name.hasPrefix("stage-"), let id = UUID(uuidString: String(name.dropFirst(6))),
                  name == "stage-" + id.uuidString.lowercased() else { throw RecoveryStagingError.invalidState }
            try verify(root.appendingPathComponent(name, isDirectory: true), isDirectory: true)
        }
        try readExact(root.appendingPathComponent(Self.rootVersion), expected: Self.rootBytes)
    }
    #if DEBUG
    func verifyStage(_ directory: URL, id: UUID) throws {
        try verify(directory, isDirectory: true)
        guard try names(directory) == [Self.stageLock, Self.stageVersion, Self.payloadName, Self.completeName] else {
            throw RecoveryStagingError.invalidState
        }
        try verify(directory.appendingPathComponent(Self.stageLock), isDirectory: false)
        try readExact(directory.appendingPathComponent(Self.stageVersion), expected: Self.marker(id))
        try readExact(directory.appendingPathComponent(Self.payloadName), expected: Self.syntheticPayload)
        try readExact(directory.appendingPathComponent(Self.completeName), expected: Self.completeBytes)
    }
    #endif
}
