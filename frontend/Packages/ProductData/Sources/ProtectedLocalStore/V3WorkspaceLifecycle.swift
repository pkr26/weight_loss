import Darwin
import DomainTypes
import Foundation

public enum V3WorkspaceLifecycleError: Error, Equatable, Sendable {
    case unavailable, busy, invalidState, uncertain, indeterminate, fenced
}
#if DEBUG
public enum V3WorkspaceLifecycleBoundary: Sendable {
    case afterDirectory, afterLock, beforeStartedCreation, afterStartedWrite, afterStartedSync
    case beforeWorkspaceCreation, afterWorkspaceCreation
    case afterLocatorCreation, afterLocatorWrite, afterLocatorSync, afterRename, afterDirectorySync
}
private typealias V3LifecycleFailure = V3WorkspaceLifecycleBoundary
#else
private enum V3LifecycleFailure {
    case afterDirectory, afterLock, beforeStartedCreation, afterStartedWrite, afterStartedSync
    case beforeWorkspaceCreation, afterWorkspaceCreation
    case afterLocatorCreation, afterLocatorWrite, afterLocatorSync, afterRename, afterDirectorySync
}
#endif

/// Explicit fresh-workspace creation and fail-closed lookup for the V3 owner.
/// Neither this locator nor a successful open proves erasure or anti-rollback.
public struct V3WorkspaceLifecycle: Sendable {
    private let root: URL
    private let workspaceRoot: URL
    private let deviceID: DeviceID
    private let protection: RepositoryProtection
    private let readInstallationDeviceID: @Sendable () throws -> DeviceID
    #if DEBUG
    private let boundary: (@Sendable (V3WorkspaceLifecycleBoundary) -> Void)?
    private let operationBarrier: (@Sendable (FencedGuestOperationBoundary) async -> Void)?
    private let intentBoundary: (@Sendable (FencedGuestIntentBoundary) -> Void)?
    private let statusBoundary: (@Sendable (V3ResetStatusBoundary) -> Void)?
    #endif
    private static let lockName = ".locator.lock"
    private static let startedName = "creation.started"
    private static let pendingName = "locator.pending"
    private static let activeName = "locator.active"

    public init() throws {
        #if os(iOS)
        let installation: GuestWorkspaceIdentity
        do { installation = try GuestWorkspaceIdentityStore().loadExisting() }
        catch { throw V3WorkspaceLifecycleError.unavailable }
        let home = URL(fileURLWithPath: NSHomeDirectory(), isDirectory: true).resolvingSymlinksInPath()
        let support: URL
        do { support = try FileManager.default.url(for: .applicationSupportDirectory, in: .userDomainMask, appropriateFor: nil, create: true).resolvingSymlinksInPath() }
        catch { throw V3WorkspaceLifecycleError.unavailable }
        guard support.pathComponents == home.appendingPathComponent("Library/Application Support", isDirectory: true).pathComponents else {
            throw V3WorkspaceLifecycleError.invalidState
        }
        root = support.appendingPathComponent("V3WorkspaceLocatorV1", isDirectory: true)
        workspaceRoot = support.appendingPathComponent("FencedGuestWorkspaceV3", isDirectory: true)
        deviceID = installation.deviceID; protection = .platform
        readInstallationDeviceID = { try GuestWorkspaceIdentityStore().loadExisting().deviceID }
        #if DEBUG
        boundary = nil; operationBarrier = nil; intentBoundary = nil; statusBoundary = nil
        #endif
        #else
        throw V3WorkspaceLifecycleError.unavailable
        #endif
    }
    #if DEBUG
    /// Synthetic temp roots with injectable protection and installation readers.
    /// File type, link and backup-exclusion checks still run.
    public init(syntheticRoot: URL, syntheticWorkspaceRoot: URL, deviceID: DeviceID,
                protectionCheck: @escaping @Sendable (URL) throws -> Void,
                boundary: (@Sendable (V3WorkspaceLifecycleBoundary) -> Void)? = nil,
                operationBarrier: (@Sendable (FencedGuestOperationBoundary) async -> Void)? = nil,
                intentBoundary: (@Sendable (FencedGuestIntentBoundary) -> Void)? = nil,
                statusBoundary: (@Sendable (V3ResetStatusBoundary) -> Void)? = nil,
                readInstallationDeviceID: (@Sendable () throws -> DeviceID)? = nil) throws {
        let base = URL(fileURLWithPath: NSTemporaryDirectory(), isDirectory: true).standardizedFileURL
        func checked(_ value: URL) throws -> URL {
            let url = value.standardizedFileURL
            guard url.pathComponents.count > base.pathComponents.count,
                  Array(url.pathComponents.prefix(base.pathComponents.count)) == base.pathComponents else {
                throw V3WorkspaceLifecycleError.invalidState
            }
            var current = base
            for component in url.pathComponents.dropFirst(base.pathComponents.count).dropLast() {
                current.appendPathComponent(component, isDirectory: true)
                var info = stat()
                guard lstat(current.path, &info) == 0, (info.st_mode & S_IFMT) == S_IFDIR else {
                    throw V3WorkspaceLifecycleError.invalidState
                }
            }
            return url
        }
        root = try checked(syntheticRoot); workspaceRoot = try checked(syntheticWorkspaceRoot)
        guard !root.pathComponents.starts(with: workspaceRoot.pathComponents),
              !workspaceRoot.pathComponents.starts(with: root.pathComponents) else { throw V3WorkspaceLifecycleError.invalidState }
        self.deviceID = deviceID; protection = .synthetic(protectionCheck)
        self.readInstallationDeviceID = readInstallationDeviceID ?? { deviceID }
        self.boundary = boundary; self.operationBarrier = operationBarrier; self.intentBoundary = intentBoundary
        self.statusBoundary = statusBoundary
    }
    #endif

    /// Creates a deliberately new workspace; it never adopts an existing V3 root.
    public func createFreshWorkspace() throws -> FencedGuestRepositoryV3 { try create(failure: nil) }
    /// Opens only the workspace bound by an existing complete locator; no fallback.
    public func openExistingWorkspace() throws -> FencedGuestRepositoryV3 { try open() }
    /// A momentary observation, not proof of erasure or permission to clean up.
    /// Does not open SQLite/SwiftData and requires all cooperating owners to exit.
    public func inspectResetIntent() throws -> V3ResetIntentStatus {
        do {
            try verifyCurrentInstallation()
            try RepositoryStorage.verifyItem(root, directory: true, protection: protection)
            let fd = try acquire()
            defer { _ = flock(fd, LOCK_UN); _ = Darwin.close(fd) }
            #if DEBUG
            statusBoundary?(.afterLocatorLock)
            #endif
            let workspace = try binding()
            let identity = GuestWorkspaceIdentity(workspaceID: workspace, deviceID: deviceID)
            let status = try FencedGuestRepositoryV3.inspectLocalReset(root: workspaceRoot, identity: identity, protection: protection) { point in
                #if DEBUG
                statusBoundary?(point)
                #endif
            }
            guard try binding() == workspace else { throw V3WorkspaceLifecycleError.invalidState }
            return status
        } catch let known as V3WorkspaceLifecycleError { throw known }
        catch let error as FencedGuestRepositoryError {
            switch error {
            case .busy: throw V3WorkspaceLifecycleError.busy
            case .invalidState: throw V3WorkspaceLifecycleError.invalidState
            case .uncertain: throw V3WorkspaceLifecycleError.uncertain
            default: throw V3WorkspaceLifecycleError.unavailable
            }
        } catch { throw V3WorkspaceLifecycleError.unavailable }
    }
    #if DEBUG
    public func createFreshWorkspace(injecting failure: V3WorkspaceLifecycleBoundary) throws -> FencedGuestRepositoryV3 {
        try create(failure: failure)
    }
    #endif

    private func started(_ operation: UUID) -> Data {
        Data("v3-locator-creation:1\ndevice:\(deviceID.rawValue.uuidString.lowercased())\noperation:\(operation.uuidString.lowercased())\n".utf8)
    }
    private func active(_ workspace: WorkspaceID, _ operation: UUID) -> Data {
        Data("v3-workspace-locator:1\nworkspace:\(workspace.rawValue.uuidString.lowercased())\ndevice:\(deviceID.rawValue.uuidString.lowercased())\ncreation:\(operation.uuidString.lowercased())\n".utf8)
    }
    private func create(failure: V3LifecycleFailure?) throws -> FencedGuestRepositoryV3 {
        var createdRoot = false
        do {
            try verifyCurrentInstallation()
            try requireWorkspaceAbsent()
            guard mkdir(root.path, 0o700) == 0 else { throw V3WorkspaceLifecycleError.invalidState }
            createdRoot = true
            try RepositoryStorage.prepareDirectory(root, protection: protection)
            try checkpoint(.afterDirectory, failure)
            try RepositoryStorage.createEmptyFile(root.appendingPathComponent(Self.lockName), protection: protection)
            let fd = try acquire()
            defer { _ = flock(fd, LOCK_UN); _ = Darwin.close(fd) }
            try checkpoint(.afterLock, failure)
            guard try RepositoryStorage.names(root) == [Self.lockName] else { throw V3WorkspaceLifecycleError.invalidState }
            let operation = UUID()
            try checkpoint(.beforeStartedCreation, failure)
            try RepositoryStorage.writeNewFile(root.appendingPathComponent(Self.startedName), data: started(operation), protection: protection)
            try checkpoint(.afterStartedWrite, failure)
            try sync(root); try sync(root.deletingLastPathComponent())
            try checkpoint(.afterStartedSync, failure)
            try requireWorkspaceAbsent()
            try checkpoint(.beforeWorkspaceCreation, failure)
            let workspace = try makeWorkspace(mode: .createFreshWorkspace(deviceID: deviceID))
            try checkpoint(.afterWorkspaceCreation, failure)
            let id = workspace.identity.workspaceID
            let pending = root.appendingPathComponent(Self.pendingName)
            let output = Darwin.open(pending.path, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0o600)
            guard output >= 0 else { throw V3WorkspaceLifecycleError.unavailable }
            defer { _ = Darwin.close(output) }
            try RepositoryStorage.exclude(pending)
            try RepositoryStorage.verifyItem(pending, directory: false, protection: protection)
            try checkpoint(.afterLocatorCreation, failure)
            let data = active(id, operation)
            try data.withUnsafeBytes { bytes in
                var offset = 0
                while offset < bytes.count {
                    let count = Darwin.write(output, bytes.baseAddress!.advanced(by: offset), bytes.count - offset)
                    guard count > 0 else { throw V3WorkspaceLifecycleError.indeterminate }
                    offset += count
                }
            }
            guard fsync(output) == 0 else { throw V3WorkspaceLifecycleError.indeterminate }
            try checkpoint(.afterLocatorWrite, failure)
            try RepositoryStorage.verifyItem(pending, directory: false, protection: protection)
            try sync(root)
            try checkpoint(.afterLocatorSync, failure)
            guard renamex_np(pending.path, root.appendingPathComponent(Self.activeName).path, UInt32(RENAME_EXCL)) == 0 else {
                throw V3WorkspaceLifecycleError.indeterminate
            }
            try checkpoint(.afterRename, failure)
            try sync(root)
            try checkpoint(.afterDirectorySync, failure)
            guard try binding() == id else { throw V3WorkspaceLifecycleError.indeterminate }
            return workspace
        } catch {
            if createdRoot { throw V3WorkspaceLifecycleError.indeterminate }
            if let known = error as? V3WorkspaceLifecycleError { throw known }
            throw V3WorkspaceLifecycleError.unavailable
        }
    }
    private func open() throws -> FencedGuestRepositoryV3 {
        do {
            try RepositoryStorage.verifyItem(root, directory: true, protection: protection)
            let fd = try acquire()
            defer { _ = flock(fd, LOCK_UN); _ = Darwin.close(fd) }
            let workspace = try binding()
            return try makeWorkspace(mode: .openExistingWorkspace(workspaceID: workspace, deviceID: deviceID))
        } catch let known as V3WorkspaceLifecycleError { throw known }
        catch let error as FencedGuestRepositoryError {
            switch error {
            case .busy: throw V3WorkspaceLifecycleError.busy
            case .fenced: throw V3WorkspaceLifecycleError.fenced
            case .uncertain: throw V3WorkspaceLifecycleError.uncertain
            default: throw V3WorkspaceLifecycleError.unavailable
            }
        } catch { throw V3WorkspaceLifecycleError.unavailable }
    }

    private func binding() throws -> WorkspaceID {
        try RepositoryStorage.verifyItem(root, directory: true, protection: protection)
        let entries = try RepositoryStorage.names(root)
        let allowed: Set<String> = [Self.lockName, Self.startedName, Self.pendingName, Self.activeName]
        guard entries.contains(Self.lockName), entries.isSubset(of: allowed) else { throw V3WorkspaceLifecycleError.invalidState }
        for name in entries { try RepositoryStorage.verifyItem(root.appendingPathComponent(name), directory: false, protection: protection) }
        guard !entries.contains(Self.pendingName), entries.contains(Self.startedName), entries.contains(Self.activeName) else {
            throw V3WorkspaceLifecycleError.uncertain
        }
        let startBytes = try RepositoryStorage.readBounded(root.appendingPathComponent(Self.startedName), limit: 256)
        guard let startText = String(data: startBytes, encoding: .utf8) else { throw V3WorkspaceLifecycleError.invalidState }
        let startLines = startText.split(separator: "\n", omittingEmptySubsequences: false)
        guard startLines.count == 4, startLines[3].isEmpty, startLines[2].hasPrefix("operation:"),
              let operation = UUID(uuidString: String(startLines[2].dropFirst("operation:".count))), Self.valid(operation),
              startBytes == started(operation) else { throw V3WorkspaceLifecycleError.invalidState }
        let bytes = try RepositoryStorage.readBounded(root.appendingPathComponent(Self.activeName), limit: 256)
        guard let text = String(data: bytes, encoding: .utf8) else { throw V3WorkspaceLifecycleError.invalidState }
        let lines = text.split(separator: "\n", omittingEmptySubsequences: false)
        guard lines.count == 5, lines[4].isEmpty, lines[1].hasPrefix("workspace:"),
              let uuid = UUID(uuidString: String(lines[1].dropFirst("workspace:".count))), let workspace = WorkspaceID(rawValue: uuid),
              bytes == active(workspace, operation) else { throw V3WorkspaceLifecycleError.invalidState }
        return workspace
    }
    private func makeWorkspace(mode: FencedGuestRepositoryOpenMode) throws -> FencedGuestRepositoryV3 {
        switch protection {
        case .platform:
            return try FencedGuestRepositoryV3(mode: mode)
        #if DEBUG
        case .synthetic(let check):
            try verifyCurrentInstallation()
            return try FencedGuestRepositoryV3(syntheticRoot: workspaceRoot, mode: mode, protectionCheck: check,
                                               barrier: operationBarrier, intentBoundary: intentBoundary)
        #endif
        }
    }
    private func verifyCurrentInstallation() throws {
        let current: DeviceID
        do { current = try readInstallationDeviceID() }
        catch { throw V3WorkspaceLifecycleError.unavailable }
        guard current == deviceID else { throw V3WorkspaceLifecycleError.invalidState }
    }
    private func requireWorkspaceAbsent() throws {
        var info = stat()
        guard lstat(workspaceRoot.path, &info) != 0 else { throw V3WorkspaceLifecycleError.invalidState }
        guard errno == ENOENT else { throw V3WorkspaceLifecycleError.unavailable }
    }
    private func acquire() throws -> Int32 {
        let lock = root.appendingPathComponent(Self.lockName)
        try RepositoryStorage.verifyItem(root, directory: true, protection: protection)
        try RepositoryStorage.verifyItem(lock, directory: false, protection: protection)
        let fd = Darwin.open(lock.path, O_RDWR | O_NOFOLLOW | O_CLOEXEC)
        guard fd >= 0 else { throw V3WorkspaceLifecycleError.unavailable }
        var opened = stat(), path = stat()
        guard fstat(fd, &opened) == 0, lstat(lock.path, &path) == 0,
              (opened.st_mode & S_IFMT) == S_IFREG, opened.st_nlink == 1,
              opened.st_dev == path.st_dev, opened.st_ino == path.st_ino else {
            _ = Darwin.close(fd); throw V3WorkspaceLifecycleError.invalidState
        }
        guard flock(fd, LOCK_EX | LOCK_NB) == 0 else { _ = Darwin.close(fd); throw V3WorkspaceLifecycleError.busy }
        return fd
    }
    private func sync(_ directory: URL) throws {
        let fd = Darwin.open(directory.path, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
        guard fd >= 0 else { throw V3WorkspaceLifecycleError.unavailable }
        defer { _ = Darwin.close(fd) }
        guard fsync(fd) == 0 else { throw V3WorkspaceLifecycleError.unavailable }
    }
    private func checkpoint(_ point: V3LifecycleFailure, _ failure: V3LifecycleFailure?) throws {
        #if DEBUG
        boundary?(point)
        #endif
        if point == failure { throw V3WorkspaceLifecycleError.indeterminate }
    }
    private static func valid(_ id: UUID) -> Bool {
        let bytes = withUnsafeBytes(of: id.uuid) { Array($0) }
        return bytes[6] & 0xf0 == 0x40 && bytes[8] & 0xc0 == 0x80
    }
}
