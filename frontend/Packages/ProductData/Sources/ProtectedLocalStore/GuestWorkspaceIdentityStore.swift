import Darwin
import DomainTypes
import Foundation

public struct GuestWorkspaceIdentity: Equatable, Sendable {
    public let workspaceID: WorkspaceID
    public let deviceID: DeviceID
}

/// Errors are intentionally generic and contain neither identifiers nor paths.
public enum GuestIdentityError: Error, Equatable, Sendable {
    case unavailable, busy, invalidState, unsupportedVersion, indeterminate
}

private enum IdentityProtection: Sendable {
    case platform
    #if DEBUG
    case synthetic(@Sendable (URL) throws -> Void)
    #endif
}

#if DEBUG
public enum GuestIdentityFailurePoint: Sendable {
    case afterDirectory, afterLock, afterPending, afterWrite, afterRename, afterDirectorySync
}
#endif

/// A private local identity, not an account, authorization credential or health store.
/// Initializing a fresh workspace is an explicit caller decision; a missing store
/// cannot establish that a prior workspace never existed.
public struct GuestWorkspaceIdentityStore: Sendable {
    private let directory: URL
    private let protection: IdentityProtection

    public init() throws {
        #if os(iOS)
        do {
            let home = URL(fileURLWithPath: NSHomeDirectory(), isDirectory: true).resolvingSymlinksInPath()
            let support = try FileManager.default.url(for: .applicationSupportDirectory, in: .userDomainMask,
                                                      appropriateFor: nil, create: true).resolvingSymlinksInPath()
            guard support.pathComponents == home.appendingPathComponent("Library/Application Support", isDirectory: true).pathComponents else {
                throw GuestIdentityError.invalidState
            }
            directory = support.appendingPathComponent("GuestWorkspaceIdentity", isDirectory: true)
            protection = .platform
        } catch let error as GuestIdentityError { throw error }
        catch { throw GuestIdentityError.unavailable }
        #else
        throw GuestIdentityError.unavailable
        #endif
    }

    #if DEBUG
    /// The injected check replaces only protection-attribute inspection; type,
    /// backup exclusion, layout, and all storage checks still run.
    public init(syntheticDirectory: URL, protectionCheck: @escaping @Sendable (URL) throws -> Void) throws {
        let root = URL(fileURLWithPath: NSTemporaryDirectory(), isDirectory: true).resolvingSymlinksInPath()
        let target = syntheticDirectory.standardizedFileURL.resolvingSymlinksInPath()
        guard target.pathComponents.count > root.pathComponents.count,
              Array(target.pathComponents.prefix(root.pathComponents.count)) == root.pathComponents else {
            throw GuestIdentityError.invalidState
        }
        directory = target
        protection = .synthetic(protectionCheck)
    }
    public init(syntheticDirectoryWithPlatformVerifier testDirectory: URL) throws {
        let root = URL(fileURLWithPath: NSTemporaryDirectory(), isDirectory: true).resolvingSymlinksInPath()
        let target = testDirectory.standardizedFileURL.resolvingSymlinksInPath()
        guard target.pathComponents.count > root.pathComponents.count,
              Array(target.pathComponents.prefix(root.pathComponents.count)) == root.pathComponents else {
            throw GuestIdentityError.invalidState
        }
        directory = target
        protection = .platform
    }
    #endif

    /// Only call after the application has explicitly authorized a new workspace.
    public func createFresh() throws -> GuestWorkspaceIdentity { try create(failure: nil) }
    /// Never creates or replaces a missing, partial, corrupt or unsupported store.
    public func loadExisting() throws -> GuestWorkspaceIdentity { try load() }

    #if DEBUG
    public func createFresh(injecting failure: GuestIdentityFailurePoint) throws -> GuestWorkspaceIdentity {
        try create(failure: failure)
    }
    #endif
}

private extension GuestWorkspaceIdentityStore {
    static var lockName: String { ".identity.lock" }
    static var pendingName: String { ".identity.pending" }
    static var identityName: String { "identity.v1" }
    #if DEBUG
    typealias Failure = GuestIdentityFailurePoint
    #else
    enum Failure { case afterDirectory, afterLock, afterPending, afterWrite, afterRename, afterDirectorySync }
    #endif

    func create(failure: Failure?) throws -> GuestWorkspaceIdentity {
        var lock: Int32 = -1
        var committed = false
        defer { if lock >= 0 { _ = flock(lock, LOCK_UN); _ = Darwin.close(lock) } }
        do {
            guard mkdir(directory.path, 0o700) == 0 else {
                throw errno == EEXIST ? GuestIdentityError.invalidState : GuestIdentityError.unavailable
            }
            try FileManager.default.setAttributes([.protectionKey: FileProtectionType.complete,
                                                   .posixPermissions: 0o700], ofItemAtPath: directory.path)
            try Self.exclude(directory)
            try verify(directory, directory: true)
            if failure == .afterDirectory { throw GuestIdentityError.unavailable }
            let lockURL = directory.appendingPathComponent(Self.lockName)
            lock = Darwin.open(lockURL.path, O_RDWR | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0o600)
            guard lock >= 0 else { throw GuestIdentityError.unavailable }
            try Self.exclude(lockURL)
            try verify(lockURL, directory: false)
            guard flock(lock, LOCK_EX | LOCK_NB) == 0 else { throw GuestIdentityError.busy }
            if failure == .afterLock { throw GuestIdentityError.unavailable }
            guard try names() == [Self.lockName] else { throw GuestIdentityError.invalidState }
            guard let workspace = WorkspaceID(rawValue: UUID()), let device = DeviceID(rawValue: UUID()) else {
                throw GuestIdentityError.unavailable
            }
            let identity = GuestWorkspaceIdentity(workspaceID: workspace, deviceID: device)
            let content = "guest-identity:1\nworkspace:\(workspace.rawValue.uuidString.lowercased())\ndevice:\(device.rawValue.uuidString.lowercased())\n"
            let pending = directory.appendingPathComponent(Self.pendingName)
            let fd = Darwin.open(pending.path, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0o600)
            guard fd >= 0 else { throw GuestIdentityError.unavailable }
            defer { _ = Darwin.close(fd) }
            try Self.exclude(pending)
            try verify(pending, directory: false)
            if failure == .afterPending { throw GuestIdentityError.unavailable }
            let data = Data(content.utf8)
            try data.withUnsafeBytes { bytes in
                var offset = 0
                while offset < bytes.count {
                    let count = Darwin.write(fd, bytes.baseAddress!.advanced(by: offset), bytes.count - offset)
                    guard count > 0 else { throw GuestIdentityError.unavailable }
                    offset += count
                }
            }
            guard fsync(fd) == 0 else { throw GuestIdentityError.unavailable }
            if failure == .afterWrite { throw GuestIdentityError.unavailable }
            try verify(pending, directory: false)
            let target = directory.appendingPathComponent(Self.identityName)
            guard renamex_np(pending.path, target.path, UInt32(RENAME_EXCL)) == 0 else { throw GuestIdentityError.unavailable }
            committed = true
            if failure == .afterRename { throw GuestIdentityError.indeterminate }
            let directoryFD = Darwin.open(directory.path, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
            guard directoryFD >= 0 else { throw GuestIdentityError.indeterminate }
            defer { _ = Darwin.close(directoryFD) }
            guard fsync(directoryFD) == 0 else { throw GuestIdentityError.indeterminate }
            if failure == .afterDirectorySync { throw GuestIdentityError.indeterminate }
            try verify(directory, directory: true)
            try verify(target, directory: false)
            guard try names() == [Self.lockName, Self.identityName] else { throw GuestIdentityError.indeterminate }
            return identity
        } catch let error as GuestIdentityError {
            if committed { throw GuestIdentityError.indeterminate }
            throw error
        } catch { throw committed ? GuestIdentityError.indeterminate : GuestIdentityError.unavailable }
    }

    func load() throws -> GuestWorkspaceIdentity {
        var lock: Int32 = -1
        defer { if lock >= 0 { _ = flock(lock, LOCK_UN); _ = Darwin.close(lock) } }
        do {
            try verify(directory, directory: true)
            let lockURL = directory.appendingPathComponent(Self.lockName)
            try verify(lockURL, directory: false)
            lock = Darwin.open(lockURL.path, O_RDWR | O_NOFOLLOW | O_CLOEXEC)
            guard lock >= 0 else { throw GuestIdentityError.unavailable }
            var info = stat()
            guard fstat(lock, &info) == 0, (info.st_mode & S_IFMT) == S_IFREG, info.st_nlink == 1 else {
                throw GuestIdentityError.invalidState
            }
            guard flock(lock, LOCK_EX | LOCK_NB) == 0 else { throw GuestIdentityError.busy }
            guard try names() == [Self.lockName, Self.identityName] else { throw GuestIdentityError.invalidState }
            let file = directory.appendingPathComponent(Self.identityName)
            try verify(directory, directory: true)
            try verify(lockURL, directory: false)
            try verify(file, directory: false)
            let fd = Darwin.open(file.path, O_RDONLY | O_NOFOLLOW | O_CLOEXEC)
            guard fd >= 0 else { throw GuestIdentityError.unavailable }
            defer { _ = Darwin.close(fd) }
            guard fstat(fd, &info) == 0, (info.st_mode & S_IFMT) == S_IFREG, info.st_nlink == 1,
                  info.st_size > 0, info.st_size <= 256 else { throw GuestIdentityError.invalidState }
            var bytes = [UInt8](repeating: 0, count: Int(info.st_size) + 1)
            let count = Darwin.read(fd, &bytes, bytes.count)
            guard count == info.st_size, let text = String(bytes: bytes.prefix(count), encoding: .utf8) else {
                throw GuestIdentityError.invalidState
            }
            let lines = text.split(separator: "\n", omittingEmptySubsequences: false)
            guard lines.count == 4, lines[3].isEmpty else { throw GuestIdentityError.invalidState }
            guard lines[0] == "guest-identity:1" else {
                if lines[0].hasPrefix("guest-identity:") { throw GuestIdentityError.unsupportedVersion }
                throw GuestIdentityError.invalidState
            }
            guard lines[1].hasPrefix("workspace:"), lines[2].hasPrefix("device:") else { throw GuestIdentityError.invalidState }
            let workspaceText = String(lines[1].dropFirst("workspace:".count))
            let deviceText = String(lines[2].dropFirst("device:".count))
            guard let workspaceUUID = UUID(uuidString: workspaceText), workspaceUUID.uuidString.lowercased() == workspaceText,
                  let deviceUUID = UUID(uuidString: deviceText), deviceUUID.uuidString.lowercased() == deviceText,
                  let workspace = WorkspaceID(rawValue: workspaceUUID), let device = DeviceID(rawValue: deviceUUID) else {
                throw GuestIdentityError.invalidState
            }
            return GuestWorkspaceIdentity(workspaceID: workspace, deviceID: device)
        } catch let error as GuestIdentityError { throw error }
        catch { throw GuestIdentityError.unavailable }
    }

    func names() throws -> Set<String> { Set(try FileManager.default.contentsOfDirectory(atPath: directory.path)) }
    static func exclude(_ url: URL) throws {
        var value = URLResourceValues()
        value.isExcludedFromBackup = true
        var url = url
        try url.setResourceValues(value)
    }
    func verify(_ url: URL, directory isDirectory: Bool) throws {
        var info = stat()
        guard lstat(url.path, &info) == 0 else { throw GuestIdentityError.unavailable }
        guard isDirectory ? (info.st_mode & S_IFMT) == S_IFDIR : ((info.st_mode & S_IFMT) == S_IFREG && info.st_nlink == 1) else {
            throw GuestIdentityError.invalidState
        }
        var fresh = URL(fileURLWithPath: url.path, isDirectory: isDirectory)
        fresh.removeCachedResourceValue(forKey: .isExcludedFromBackupKey)
        guard try fresh.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup == true else {
            throw GuestIdentityError.unavailable
        }
        switch protection {
        case .platform:
            let attrs = try FileManager.default.attributesOfItem(atPath: url.path)
            guard attrs[.protectionKey] as? FileProtectionType == .complete else { throw GuestIdentityError.unavailable }
        #if DEBUG
        case .synthetic(let check): try check(url)
        #endif
        }
    }
}
