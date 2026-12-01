import CoreData
import Darwin
import DomainTypes
import Foundation
import SwiftData
import Synchronization

/// Errors intentionally omit paths, identifiers, and file contents.
public enum RecoveryAdmissionError: Error, Equatable, Sendable {
    case unavailable, busy, invalidState, identityMismatch, capacityExceeded
}

/// Describes the intended use of an admitted candidate, not proof of recoverability.
public enum RecoveryAdmissionPurpose: String, Sendable { case repositoryRecoveryCandidate }

/// These limits are fixed when the private root is created. They bound admitted
/// streamed file bytes and stage count, not framework sidecars or total disk use.
public struct RecoveryAdmissionLimits: Sendable {
    public let stages: Int
    public let copiedBytes: UInt64
    public init(stages: Int, copiedBytes: UInt64) {
        self.stages = stages; self.copiedBytes = copiedBytes
    }
}

public struct RecoveryAdmissionResult: Sendable {
    public let id: UUID
    public let copiedBytes: UInt64
}

#if DEBUG
public enum RecoveryAdmissionFailure: Sendable { case afterDirectory, afterMarker, afterFirstCopy, beforeCompletion }
#endif

private enum AdmissionLifetime {
    static let descriptors = Mutex<[Int32]>([])
    static func retain(_ descriptor: Int32) { descriptors.withLock { $0.append(descriptor) } }
}

/// Admits protected, schema-checked candidate copies of the local guest store.
/// Nothing here establishes recovery, erasure, or real-health readiness. A
/// successful stage has no public read/delete API and stays leased to process exit.
public struct RecoveryAdmission: Sendable {
    private let root: URL
    private let source: URL
    private let identity: GuestWorkspaceIdentity
    private let purpose: RecoveryAdmissionPurpose
    private let limits: RecoveryAdmissionLimits
    private let protection: RepositoryProtection
    #if DEBUG
    private let beforeCopy: (@Sendable (URL, URL) throws -> Void)?
    private let diagnostic: (@Sendable (String) -> Void)?
    #endif

    public init(identity: GuestWorkspaceIdentity, purpose: RecoveryAdmissionPurpose,
                limits: RecoveryAdmissionLimits) throws {
        #if os(iOS)
        do {
            let home = URL(fileURLWithPath: NSHomeDirectory(), isDirectory: true).resolvingSymlinksInPath()
            let support = try FileManager.default.url(for: .applicationSupportDirectory, in: .userDomainMask,
                                                       appropriateFor: nil, create: true).resolvingSymlinksInPath()
            guard support.pathComponents == home.appendingPathComponent("Library/Application Support", isDirectory: true).pathComponents,
                  limits.stages > 0, limits.copiedBytes > 0 else { throw RecoveryAdmissionError.invalidState }
            root = support.appendingPathComponent("RecoveryAdmissionV1", isDirectory: true)
            source = support.appendingPathComponent("GuestLocalRepositoryV2", isDirectory: true)
            self.identity = identity; self.purpose = purpose; self.limits = limits; protection = .platform
            #if DEBUG
            beforeCopy = nil
            diagnostic = nil
            #endif
        } catch let error as RecoveryAdmissionError { throw error }
        catch { throw RecoveryAdmissionError.unavailable }
        #else
        throw RecoveryAdmissionError.unavailable
        #endif
    }

    #if DEBUG
    /// Paths are restricted to synthetic descendants of the process temp root.
    /// Only protection metadata is injectable; type, link and backup checks remain.
    public init(syntheticRoot: URL, syntheticSource: URL, identity: GuestWorkspaceIdentity,
                purpose: RecoveryAdmissionPurpose, limits: RecoveryAdmissionLimits,
                protectionCheck: @escaping @Sendable (URL) throws -> Void,
                beforeCopy: (@Sendable (URL, URL) throws -> Void)? = nil,
                diagnostic: (@Sendable (String) -> Void)? = nil) throws {
        let base = URL(fileURLWithPath: NSTemporaryDirectory(), isDirectory: true).standardizedFileURL
        func checked(_ value: URL) throws -> URL {
            let url = value.standardizedFileURL
            guard url.pathComponents.count > base.pathComponents.count,
                  Array(url.pathComponents.prefix(base.pathComponents.count)) == base.pathComponents else {
                throw RecoveryAdmissionError.invalidState
            }
            var current = base
            for component in url.pathComponents.dropFirst(base.pathComponents.count).dropLast() {
                current.appendPathComponent(component, isDirectory: true)
                var info = stat()
                guard lstat(current.path, &info) == 0, (info.st_mode & S_IFMT) == S_IFDIR else {
                    throw RecoveryAdmissionError.invalidState
                }
            }
            return url
        }
        guard limits.stages > 0, limits.copiedBytes > 0 else { throw RecoveryAdmissionError.invalidState }
        root = try checked(syntheticRoot); source = try checked(syntheticSource)
        guard root != source else { throw RecoveryAdmissionError.invalidState }
        self.identity = identity; self.purpose = purpose; self.limits = limits
        protection = .synthetic(protectionCheck)
        self.beforeCopy = beforeCopy
        self.diagnostic = diagnostic
    }
    #endif

    private var rootMarker: Data {
        Data("recovery-admission-root:1\nworkspace:\(identity.workspaceID.rawValue.uuidString.lowercased())\npurpose:\(purpose.rawValue)\nstages:\(limits.stages)\nbytes:\(limits.copiedBytes)\n".utf8)
    }
    private func stageMarker(_ id: UUID) -> Data {
        Data("recovery-admission-stage:1\nworkspace:\(identity.workspaceID.rawValue.uuidString.lowercased())\npurpose:\(purpose.rawValue)\nid:\(id.uuidString.lowercased())\n".utf8)
    }
    private static let rootLock = ".admission.lock"
    private static let rootVersion = "root.version"
    private static let stageLock = ".stage.lock"
    private static let stageVersion = "stage.version"
    private static let complete = "complete.version"

    /// Explicitly creates a new root; never adopts or repairs an existing path.
    public func createFreshRoot() throws {
        do {
            guard mkdir(root.path, 0o700) == 0 else { throw RecoveryAdmissionError.invalidState }
            try RepositoryStorage.prepareDirectory(root, protection: protection)
            try RepositoryStorage.createEmptyFile(root.appendingPathComponent(Self.rootLock), protection: protection)
            let fd = try lock(root.appendingPathComponent(Self.rootLock))
            defer { _ = flock(fd, LOCK_UN); _ = Darwin.close(fd) }
            guard try RepositoryStorage.names(root) == [Self.rootLock] else { throw RecoveryAdmissionError.invalidState }
            try RepositoryStorage.writeNewFile(root.appendingPathComponent(Self.rootVersion), data: rootMarker, protection: protection)
            try sync(root); try sync(root.deletingLastPathComponent())
        } catch let error as RecoveryAdmissionError { throw error }
        catch { throw RecoveryAdmissionError.unavailable }
    }

    public func admit() throws -> RecoveryAdmissionResult { try admitInternal(failure: nil) }
    #if DEBUG
    public func admit(injecting failure: RecoveryAdmissionFailure) throws -> RecoveryAdmissionResult {
        try admitInternal(failure: failure)
    }
    #endif

    private func admitInternal(failure: AdmissionFailure?) throws -> RecoveryAdmissionResult {
        #if DEBUG
        var phase = "root"
        #endif
        do {
            try RepositoryStorage.verifyItem(root, directory: true, protection: protection)
            let rootFD = try lock(root.appendingPathComponent(Self.rootLock))
            defer { _ = flock(rootFD, LOCK_UN); _ = Darwin.close(rootFD) }
            let usage = try existingUsage()
            guard usage.count < limits.stages, usage.bytes <= limits.copiedBytes else { throw RecoveryAdmissionError.capacityExceeded }
            // The source lock is the same lock retained with the SwiftData container
            // by the cooperating repository. A previous owner must have exited.
            try RepositoryStorage.verifyItem(source, directory: true, protection: protection)
            let sourceFD = try lock(source.appendingPathComponent(RepositoryStorage.lockName))
            defer { _ = flock(sourceFD, LOCK_UN); _ = Darwin.close(sourceFD) }
            do { try RepositoryStorage.verifyStore(source, identity: identity, protection: protection) }
            catch GuestRepositoryError.identityMismatch { throw RecoveryAdmissionError.identityMismatch }
            catch { throw RecoveryAdmissionError.invalidState }
            let beforeNames = try RepositoryStorage.names(source)
            #if DEBUG
            phase = "source"
            #endif
            let store = RepositoryStorage.storeName
            guard beforeNames.contains(store + "-wal") == beforeNames.contains(store + "-shm") else { throw RecoveryAdmissionError.invalidState }
            let names = [store, store + "-wal", store + "-shm"].filter { beforeNames.contains($0) }
            var handles: [Int32] = [], before: [stat] = []
            defer { for handle in handles { _ = Darwin.close(handle) } }
            for name in names {
                let url = source.appendingPathComponent(name)
                try RepositoryStorage.verifyItem(url, directory: false, protection: protection)
                let fd = Darwin.open(url.path, O_RDONLY | O_NOFOLLOW | O_CLOEXEC)
                guard fd >= 0 else { throw RecoveryAdmissionError.unavailable }
                handles.append(fd)
                var info = stat()
                guard fstat(fd, &info) == 0, (info.st_mode & S_IFMT) == S_IFREG,
                      info.st_nlink == 1, info.st_size >= 0, same(info, try snapshot(url)) else {
                    throw RecoveryAdmissionError.invalidState
                }
                before.append(info)
            }
            guard try RepositoryStorage.names(source) == beforeNames else { throw RecoveryAdmissionError.invalidState }
            try RepositoryStorage.verifyStore(source, identity: identity, protection: protection)
            let initial = try before.reduce(UInt64(0)) { partial, item in
                let (next, overflow) = partial.addingReportingOverflow(UInt64(item.st_size))
                guard !overflow else { throw RecoveryAdmissionError.capacityExceeded }; return next
            }
            guard initial > 0, initial <= limits.copiedBytes - usage.bytes else { throw RecoveryAdmissionError.capacityExceeded }
            let id = UUID()
            #if DEBUG
            phase = "stage"
            #endif
            let directory = root.appendingPathComponent("stage-" + id.uuidString.lowercased(), isDirectory: true)
            guard mkdir(directory.path, 0o700) == 0 else { throw RecoveryAdmissionError.unavailable }
            try RepositoryStorage.prepareDirectory(directory, protection: protection)
            if failure == .afterDirectory { throw RecoveryAdmissionError.unavailable }
            try RepositoryStorage.createEmptyFile(directory.appendingPathComponent(Self.stageLock), protection: protection)
            let stageFD = try lock(directory.appendingPathComponent(Self.stageLock))
            AdmissionLifetime.retain(stageFD)
            try RepositoryStorage.writeNewFile(directory.appendingPathComponent(Self.stageVersion), data: stageMarker(id), protection: protection)
            if failure == .afterMarker { throw RecoveryAdmissionError.unavailable }
            let copy = directory.appendingPathComponent("snapshot", isDirectory: true)
            let reference = directory.appendingPathComponent("reference", isDirectory: true)
            guard mkdir(copy.path, 0o700) == 0 else { throw RecoveryAdmissionError.unavailable }
            try RepositoryStorage.prepareDirectory(copy, protection: protection)
            guard mkdir(reference.path, 0o700) == 0 else { throw RecoveryAdmissionError.unavailable }
            try RepositoryStorage.prepareDirectory(reference, protection: protection)
            var copied: UInt64 = 0
            #if DEBUG
            phase = "copy"
            #endif
            for (index, name) in names.enumerated() {
                let suffix = String(name.dropFirst(store.count))
                try copyFile(handles[index], source.appendingPathComponent(name), copy.appendingPathComponent("snapshot.sqlite" + suffix),
                             expected: before[index], copied: &copied, budget: limits.copiedBytes - usage.bytes)
                if index == 0 && failure == .afterFirstCopy { throw RecoveryAdmissionError.unavailable }
            }
            guard try RepositoryStorage.names(source) == beforeNames else { throw RecoveryAdmissionError.invalidState }
            for (index, name) in names.enumerated() {
                var current = stat()
                guard fstat(handles[index], &current) == 0, same(before[index], current),
                      same(before[index], try snapshot(source.appendingPathComponent(name))) else { throw RecoveryAdmissionError.invalidState }
            }
            #if DEBUG
            phase = "validation"
            #endif
            try validate(copy: copy, reference: reference)
            #if DEBUG
            phase = "source-final"
            #endif
            guard try RepositoryStorage.names(source) == beforeNames else { throw RecoveryAdmissionError.invalidState }
            for (index, name) in names.enumerated() {
                var current = stat()
                guard fstat(handles[index], &current) == 0, same(before[index], current),
                      same(before[index], try snapshot(source.appendingPathComponent(name))) else { throw RecoveryAdmissionError.invalidState }
            }
            try RepositoryStorage.verifyStore(source, identity: identity, protection: protection)
            if failure == .beforeCompletion { throw RecoveryAdmissionError.unavailable }
            try RepositoryStorage.writeNewFile(directory.appendingPathComponent(Self.complete),
                                               data: Data("complete:1\nbytes:\(copied)\n".utf8), protection: protection)
            try sync(copy); try sync(reference); try sync(directory); try sync(root)
            return RecoveryAdmissionResult(id: id, copiedBytes: copied)
        } catch {
            #if DEBUG
            diagnostic?(phase)
            #endif
            if let error = error as? RecoveryAdmissionError { throw error }
            throw RecoveryAdmissionError.unavailable
        }
    }

    private func existingUsage() throws -> (count: Int, bytes: UInt64) {
        try RepositoryStorage.verifyItem(root, directory: true, protection: protection)
        try exact(root.appendingPathComponent(Self.rootVersion), rootMarker)
        let entries = try RepositoryStorage.names(root)
        guard entries.contains(Self.rootLock), entries.contains(Self.rootVersion) else { throw RecoveryAdmissionError.invalidState }
        var count = 0, bytes: UInt64 = 0
        for name in entries.sorted() where name != Self.rootLock && name != Self.rootVersion {
            guard name.hasPrefix("stage-"), let id = UUID(uuidString: String(name.dropFirst(6))),
                  name == "stage-" + id.uuidString.lowercased() else { throw RecoveryAdmissionError.invalidState }
            let directory = root.appendingPathComponent(name, isDirectory: true)
            try RepositoryStorage.verifyItem(directory, directory: true, protection: protection)
            let fd = try lock(directory.appendingPathComponent(Self.stageLock))
            defer { _ = flock(fd, LOCK_UN); _ = Darwin.close(fd) }
            guard try RepositoryStorage.names(directory) == [Self.stageLock, Self.stageVersion, Self.complete, "snapshot", "reference"] else {
                throw RecoveryAdmissionError.invalidState
            }
            try exact(directory.appendingPathComponent(Self.stageVersion), stageMarker(id))
            let completionURL = directory.appendingPathComponent(Self.complete)
            try RepositoryStorage.verifyItem(completionURL, directory: false, protection: protection)
            let completion = try RepositoryStorage.readBounded(completionURL, limit: 100)
            guard let text = String(data: completion, encoding: .utf8), text.hasPrefix("complete:1\nbytes:"), text.hasSuffix("\n"),
                  let value = UInt64(text.dropFirst("complete:1\nbytes:".count).dropLast()), value > 0,
                  completion == Data("complete:1\nbytes:\(value)\n".utf8) else { throw RecoveryAdmissionError.invalidState }
            var presentSnapshotBytes: UInt64 = 0
            for (folderName, allowed, required) in [("snapshot", RepositoryStorage.copyNames, "snapshot.sqlite"),
                                                     ("reference", RepositoryStorage.referenceNames, "reference.sqlite")] {
                let folder = directory.appendingPathComponent(folderName, isDirectory: true)
                try RepositoryStorage.verifyItem(folder, directory: true, protection: protection)
                let members = try RepositoryStorage.names(folder)
                guard members.contains(required), members.isSubset(of: allowed) else { throw RecoveryAdmissionError.invalidState }
                for member in members {
                    let url = folder.appendingPathComponent(member)
                    try RepositoryStorage.verifyItem(url, directory: false, protection: protection)
                    if folderName == "snapshot" {
                        let item = try snapshot(url)
                        let (next, overflow) = presentSnapshotBytes.addingReportingOverflow(UInt64(item.st_size))
                        guard !overflow else { throw RecoveryAdmissionError.capacityExceeded }
                        presentSnapshotBytes = next
                    }
                }
            }
            // Sidecars may have grown after validation. Count at least their
            // current size as well as the originally streamed amount.
            let (next, overflow) = bytes.addingReportingOverflow(max(value, presentSnapshotBytes))
            guard !overflow else { throw RecoveryAdmissionError.capacityExceeded }
            bytes = next; count += 1
        }
        return (count, bytes)
    }

    private func exact(_ url: URL, _ expected: Data) throws {
        try RepositoryStorage.verifyItem(url, directory: false, protection: protection)
        guard try RepositoryStorage.readBounded(url, limit: 512) == expected else { throw RecoveryAdmissionError.invalidState }
    }
    private func lock(_ url: URL) throws -> Int32 {
        try RepositoryStorage.verifyItem(url, directory: false, protection: protection)
        let fd = Darwin.open(url.path, O_RDWR | O_NOFOLLOW | O_CLOEXEC)
        guard fd >= 0 else { throw RecoveryAdmissionError.unavailable }
        var a = stat(), b = stat()
        guard fstat(fd, &a) == 0, lstat(url.path, &b) == 0, same(a, b),
              (a.st_mode & S_IFMT) == S_IFREG, a.st_nlink == 1 else {
            _ = Darwin.close(fd); throw RecoveryAdmissionError.invalidState
        }
        guard flock(fd, LOCK_EX | LOCK_NB) == 0 else { _ = Darwin.close(fd); throw RecoveryAdmissionError.busy }
        return fd
    }
    private func snapshot(_ url: URL) throws -> stat {
        try RepositoryStorage.verifyItem(url, directory: false, protection: protection)
        var info = stat()
        guard lstat(url.path, &info) == 0, (info.st_mode & S_IFMT) == S_IFREG,
              info.st_nlink == 1, info.st_size >= 0 else { throw RecoveryAdmissionError.invalidState }
        return info
    }
    private func same(_ lhs: stat, _ rhs: stat) -> Bool {
        lhs.st_dev == rhs.st_dev && lhs.st_ino == rhs.st_ino && lhs.st_size == rhs.st_size &&
        lhs.st_mode == rhs.st_mode && lhs.st_nlink == rhs.st_nlink &&
        lhs.st_mtimespec.tv_sec == rhs.st_mtimespec.tv_sec && lhs.st_mtimespec.tv_nsec == rhs.st_mtimespec.tv_nsec &&
        lhs.st_ctimespec.tv_sec == rhs.st_ctimespec.tv_sec && lhs.st_ctimespec.tv_nsec == rhs.st_ctimespec.tv_nsec
    }
    private func copyFile(_ input: Int32, _ from: URL, _ to: URL, expected: stat, copied: inout UInt64, budget: UInt64) throws {
        var info = stat()
        guard fstat(input, &info) == 0, same(info, expected) else {
            #if DEBUG
            diagnostic?("copy-source-mismatch:device=\(info.st_dev == expected.st_dev),inode=\(info.st_ino == expected.st_ino),size=\(info.st_size == expected.st_size),mode=\(info.st_mode == expected.st_mode),links=\(info.st_nlink == expected.st_nlink),mtime=\(info.st_mtimespec.tv_sec == expected.st_mtimespec.tv_sec && info.st_mtimespec.tv_nsec == expected.st_mtimespec.tv_nsec),ctime=\(info.st_ctimespec.tv_sec == expected.st_ctimespec.tv_sec && info.st_ctimespec.tv_nsec == expected.st_ctimespec.tv_nsec)")
            #endif
            throw RecoveryAdmissionError.invalidState
        }
        let output = Darwin.open(to.path, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0o600)
        guard output >= 0 else { throw RecoveryAdmissionError.unavailable }
        defer { _ = Darwin.close(output) }
        try RepositoryStorage.exclude(to)
        try RepositoryStorage.verifyItem(to, directory: false, protection: protection)
        #if DEBUG
        try beforeCopy?(from, to)
        #endif
        var buffer = [UInt8](repeating: 0, count: 65536), total: UInt64 = 0
        while true {
            let count = Darwin.read(input, &buffer, buffer.count)
            guard count >= 0 else { throw RecoveryAdmissionError.unavailable }
            if count == 0 { break }
            let (next, overflow) = copied.addingReportingOverflow(UInt64(count))
            guard !overflow, next <= budget else { throw RecoveryAdmissionError.capacityExceeded }
            try buffer.withUnsafeBytes { raw in
                var offset = 0
                while offset < count {
                    let written = Darwin.write(output, raw.baseAddress!.advanced(by: offset), count - offset)
                    guard written > 0 else { throw RecoveryAdmissionError.unavailable }
                    offset += written
                }
            }
            copied = next; total += UInt64(count)
        }
        guard total == UInt64(expected.st_size), fstat(input, &info) == 0, same(info, expected), fsync(output) == 0 else {
            throw RecoveryAdmissionError.invalidState
        }
        try RepositoryStorage.verifyItem(to, directory: false, protection: protection)
    }
    private func validate(copy: URL, reference: URL) throws {
        let beforeCopy = try RepositoryStorage.names(copy)
        let url = reference.appendingPathComponent("reference.sqlite")
        let schema = Schema(versionedSchema: GuestRepositorySchemaV2.self)
        let config = ModelConfiguration("GuestLocalRepositoryV2", schema: schema, url: url, cloudKitDatabase: .none)
        guard config.groupAppContainerIdentifier == nil, config.cloudKitContainerIdentifier == nil else { throw RecoveryAdmissionError.invalidState }
        let container = try ModelContainer(for: schema, configurations: [config])
        RepositoryLifetime.retain(container)
        try RepositoryStorage.checkScratch(reference, allowed: RepositoryStorage.referenceNames, before: [], protection: protection)
        let beforeReference = try RepositoryStorage.names(reference)
        let result: Result<Void, Error>
        do {
            let options: [AnyHashable: Any] = [NSReadOnlyPersistentStoreOption: true]
            let expected = try NSPersistentStoreCoordinator.metadataForPersistentStore(ofType: NSSQLiteStoreType, at: url, options: options)
            let actual = try NSPersistentStoreCoordinator.metadataForPersistentStore(ofType: NSSQLiteStoreType, at: copy.appendingPathComponent("snapshot.sqlite"), options: options)
            guard let hashes = expected[NSStoreModelVersionHashesKey] as? [String: Data], !hashes.isEmpty,
                  let actualHashes = actual[NSStoreModelVersionHashesKey] as? [String: Data], hashes == actualHashes,
                  let versions = expected[NSStoreModelVersionIdentifiersKey] as? [String], !versions.isEmpty,
                  let actualVersions = actual[NSStoreModelVersionIdentifiersKey] as? [String], versions.sorted() == actualVersions.sorted() else {
                #if DEBUG
                diagnostic?("validation-metadata-mismatch")
                #endif
                throw RecoveryAdmissionError.invalidState
            }
            try RepositoryStorage.integrity(copy.appendingPathComponent("snapshot.sqlite"))
            try RepositoryStorage.checkScratch(copy, allowed: RepositoryStorage.copyNames, before: beforeCopy, protection: protection)
            let snapshotURL = copy.appendingPathComponent("snapshot.sqlite")
            let snapshotConfig = ModelConfiguration("GuestLocalRepositoryV2", schema: schema, url: snapshotURL,
                                                    allowsSave: false, cloudKitDatabase: .none)
            guard snapshotConfig.url.standardizedFileURL == snapshotURL.standardizedFileURL,
                  snapshotConfig.groupAppContainerIdentifier == nil, snapshotConfig.cloudKitContainerIdentifier == nil else {
                throw RecoveryAdmissionError.invalidState
            }
            // Only the protected copy is opened. Keep its framework resources
            // and the stage lease alive together until this process exits.
            let snapshotContainer = try ModelContainer(for: schema, configurations: [snapshotConfig])
            RepositoryLifetime.retain(snapshotContainer)
            let context = ModelContext(snapshotContainer)
            context.autosaveEnabled = false
            do { try GuestLocalRepository.validateRecoveryCandidate(context, identity: identity) }
            catch {
                #if DEBUG
                diagnostic?("validation-semantic-invalid")
                #endif
                throw error
            }
            result = .success(())
        } catch { result = .failure(error) }
        try RepositoryStorage.checkScratch(reference, allowed: RepositoryStorage.referenceNames, before: beforeReference, protection: protection)
        try RepositoryStorage.checkScratch(copy, allowed: RepositoryStorage.copyNames, before: beforeCopy, protection: protection)
        try result.get()
    }
    private func sync(_ directory: URL) throws {
        let fd = Darwin.open(directory.path, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
        guard fd >= 0 else { throw RecoveryAdmissionError.unavailable }
        defer { _ = Darwin.close(fd) }
        guard fsync(fd) == 0 else { throw RecoveryAdmissionError.unavailable }
    }
}

#if DEBUG
private typealias AdmissionFailure = RecoveryAdmissionFailure
#else
private enum AdmissionFailure { case afterDirectory, afterMarker, afterFirstCopy, beforeCompletion }
#endif
