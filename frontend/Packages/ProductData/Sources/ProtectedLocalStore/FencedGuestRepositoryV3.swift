import Darwin
import DomainTypes
import Foundation
import Synchronization

public enum FencedGuestRepositoryError: Error, Equatable, Sendable {
    case unavailable, busy, invalidState, fenced, uncertain, indeterminate
}
/// An observation of local markers only; it is not permission to erase data.
public enum V3ResetIntentStatus: Equatable, Sendable {
    case noIntentMarkerObserved
    case recorded(operationID: UUID)
    case pendingNeedsReview
}
/// Creation means a deliberately new workspace, not a first-install test or a migration.
public enum FencedGuestRepositoryOpenMode: Sendable {
    case createFreshWorkspace(deviceID: DeviceID)
    case openExistingWorkspace(workspaceID: WorkspaceID, deviceID: DeviceID)
}
#if DEBUG
public enum FencedGuestOperationBoundary: Sendable { case beforeRead, afterRead, beforeApply, afterApply }
public enum FencedGuestIntentBoundary: Sendable { case afterPendingCreation, afterPendingWrite, afterPendingSync, afterRename, afterDirectorySync }
public enum V3ResetStatusBoundary: Sendable { case afterLocatorLock, afterOwnerLock, afterRepositoryLock }
typealias V3StatusBoundaryInternal = V3ResetStatusBoundary
private typealias V3IntentFailure = FencedGuestIntentBoundary
private typealias V3ApplyFailure = GuestRepositoryFailure
#else
private enum V3IntentFailure { case afterPendingCreation, afterPendingWrite, afterPendingSync, afterRename, afterDirectorySync }
enum V3StatusBoundaryInternal { case afterLocatorLock, afterOwnerLock, afterRepositoryLock }
private enum V3ApplyFailure { case afterRecord, afterReceipt, beforeSave, afterSave }
#endif

private enum V3OwnerLifetime {
    private static let locks = Mutex<[Int32]>([])
    static func retain(_ fd: Int32) { locks.withLock { $0.append(fd) } }
}

/// Fresh-only, local-only owner. This does not migrate V2, delete data, fence
/// external flows, enforce account generations, or establish real-health readiness.
public actor FencedGuestRepositoryV3 {
    public nonisolated let identity: GuestWorkspaceIdentity
    private let owner: V3Storage
    private let repository: GuestLocalRepository
    private var operationInFlight = false
    private var blocked: FencedGuestRepositoryError?

    /// Package-internal status entry: caller already owns the locator lock.
    nonisolated static func inspectLocalReset(root: URL, identity: GuestWorkspaceIdentity,
                                              protection: RepositoryProtection,
                                              signal: (V3StatusBoundaryInternal) -> Void) throws -> V3ResetIntentStatus {
        try V3Storage.inspectLocalReset(root: root, identity: identity, protection: protection, signal: signal)
    }
    #if DEBUG
    private let barrier: (@Sendable (FencedGuestOperationBoundary) async -> Void)?
    private let intentBoundary: (@Sendable (FencedGuestIntentBoundary) -> Void)?
    #endif

    /// Production construction is routed through V3WorkspaceLifecycle so a
    /// public caller cannot bypass the durable workspace binding.
    init(mode: FencedGuestRepositoryOpenMode) throws {
        #if os(iOS)
        // Device identity is installation-scoped and must come from the existing
        // explicit identity lifecycle, not a caller-selected replacement.
        let installation: GuestWorkspaceIdentity
        do { installation = try GuestWorkspaceIdentityStore().loadExisting() }
        catch { throw FencedGuestRepositoryError.unavailable }
        switch mode {
        case .createFreshWorkspace(let device):
            guard device == installation.deviceID else { throw FencedGuestRepositoryError.invalidState }
        case .openExistingWorkspace(_, let device):
            guard device == installation.deviceID else { throw FencedGuestRepositoryError.invalidState }
        }
        let home = URL(fileURLWithPath: NSHomeDirectory(), isDirectory: true).resolvingSymlinksInPath()
        let support = try FileManager.default.url(for: .applicationSupportDirectory, in: .userDomainMask,
                                                  appropriateFor: nil, create: true).resolvingSymlinksInPath()
        guard support.pathComponents == home.appendingPathComponent("Library/Application Support", isDirectory: true).pathComponents else {
            throw FencedGuestRepositoryError.invalidState
        }
        let opened = try V3Storage.open(root: support.appendingPathComponent("FencedGuestWorkspaceV3", isDirectory: true), mode: mode, protection: .platform)
        identity = opened.identity; owner = opened.owner; repository = opened.repository
        #if DEBUG
        barrier = nil; intentBoundary = nil
        #endif
        #else
        throw FencedGuestRepositoryError.unavailable
        #endif
    }

    #if DEBUG
    /// Injects only platform protection inspection for synthetic temp paths.
    public init(syntheticRoot: URL, mode: FencedGuestRepositoryOpenMode,
                protectionCheck: @escaping @Sendable (URL) throws -> Void,
                barrier: (@Sendable (FencedGuestOperationBoundary) async -> Void)? = nil,
                intentBoundary: (@Sendable (FencedGuestIntentBoundary) -> Void)? = nil) throws {
        let base = URL(fileURLWithPath: NSTemporaryDirectory(), isDirectory: true).standardizedFileURL
        let root = syntheticRoot.standardizedFileURL
        guard root.pathComponents.count > base.pathComponents.count,
              Array(root.pathComponents.prefix(base.pathComponents.count)) == base.pathComponents else {
            throw FencedGuestRepositoryError.invalidState
        }
        var current = base
        for component in root.pathComponents.dropFirst(base.pathComponents.count).dropLast() {
            current.appendPathComponent(component, isDirectory: true)
            var info = stat()
            guard lstat(current.path, &info) == 0, (info.st_mode & S_IFMT) == S_IFDIR else {
                throw FencedGuestRepositoryError.invalidState
            }
        }
        let opened = try V3Storage.open(root: root, mode: mode, protection: .synthetic(protectionCheck))
        identity = opened.identity; owner = opened.owner; repository = opened.repository
        self.barrier = barrier; self.intentBoundary = intentBoundary
    }
    #endif

    public func read(_ recordID: RecordID) async throws -> GuestLocalRecord? {
        try await readWhileReady { try await $0.read(recordID) }
    }

    public func readSnapshot() async throws -> GuestWorkspaceReadSnapshot {
        try await readWhileReady { try await $0.readSnapshot() }
    }

    private func readWhileReady<Result: Sendable>(
        _ read: @Sendable (GuestLocalRepository) async throws -> Result
    ) async throws -> Result {
        try begin()
        defer { operationInFlight = false }
        #if DEBUG
        await barrier?(.beforeRead)
        #endif
        let value = try await read(repository)
        #if DEBUG
        await barrier?(.afterRead)
        #endif
        do { try owner.verifyReady(identity) }
        catch { blocked = .unavailable; throw FencedGuestRepositoryError.unavailable }
        return value
    }
    public func apply(_ mutation: GuestLocalMutation) async throws -> GuestLocalMutationResult {
        try await applyInternal(mutation, failure: nil)
    }
    #if DEBUG
    public func apply(_ mutation: GuestLocalMutation, injecting failure: GuestRepositoryFailure) async throws -> GuestLocalMutationResult {
        try await applyInternal(mutation, failure: failure)
    }
    #endif
    private func applyInternal(_ mutation: GuestLocalMutation, failure: V3ApplyFailure?) async throws -> GuestLocalMutationResult {
        try begin()
        defer { operationInFlight = false }
        #if DEBUG
        await barrier?(.beforeApply)
        #endif
        let value: GuestLocalMutationResult
        #if DEBUG
        if let failure { value = try await repository.apply(mutation, injecting: failure) }
        else { value = try await repository.apply(mutation) }
        #else
        value = try await repository.apply(mutation)
        #endif
        #if DEBUG
        await barrier?(.afterApply)
        #endif
        do { try owner.verifyReady(identity) }
        catch { blocked = .unavailable; throw FencedGuestRepositoryError.indeterminate }
        return value
    }
    /// Records a durable local intent and makes this owner unavailable to future
    /// reads/writes. It does not erase any data or affect other repositories.
    public func recordResetIntent(operationID: UUID) throws { try reset(operationID, failure: nil) }
    #if DEBUG
    public func recordResetIntent(operationID: UUID, injecting failure: FencedGuestIntentBoundary) throws {
        try reset(operationID, failure: failure)
    }
    #endif
    private func begin() throws {
        guard !operationInFlight else { throw FencedGuestRepositoryError.busy }
        if let blocked { throw blocked }
        do { try owner.verifyReady(identity) }
        catch let error as FencedGuestRepositoryError { blocked = error; throw error }
        catch { blocked = .unavailable; throw FencedGuestRepositoryError.unavailable }
        operationInFlight = true
    }
    private func reset(_ operationID: UUID, failure: V3IntentFailure?) throws {
        guard !operationInFlight else { throw FencedGuestRepositoryError.busy }
        if let blocked { throw blocked }
        guard V3Storage.valid(operationID) else { throw FencedGuestRepositoryError.invalidState }
        do { try owner.verifyReady(identity) }
        catch let error as FencedGuestRepositoryError { blocked = error; throw error }
        catch { blocked = .unavailable; throw FencedGuestRepositoryError.unavailable }
        // Invalidate before the first possible on-disk side effect.
        blocked = .unavailable
        do {
            try owner.record(operationID, identity: identity, failure: failure, signal: { point in
                #if DEBUG
                intentBoundary?(point)
                #endif
            })
            blocked = .fenced
        } catch let error as FencedGuestRepositoryError { throw error }
        catch { throw FencedGuestRepositoryError.unavailable }
    }
}

private struct V3Storage: Sendable {
    let root: URL
    let lease: Int32
    let protection: RepositoryProtection
    private static let lockName = ".owner.lock"
    private static let readyName = "workspace.version"
    private static let pendingName = "reset.pending"
    private static let activeName = "reset.active"
    private static let storageName = "storage"

    static func open(root: URL, mode: FencedGuestRepositoryOpenMode, protection: RepositoryProtection)
        throws -> (identity: GuestWorkspaceIdentity, owner: V3Storage, repository: GuestLocalRepository) {
        var fd: Int32 = -1, retained = false
        defer { if fd >= 0 && !retained { _ = flock(fd, LOCK_UN); _ = Darwin.close(fd) } }
        do {
            let identity: GuestWorkspaceIdentity, repoMode: GuestRepositoryOpenMode
            switch mode {
            case .createFreshWorkspace(let device):
                guard let workspace = WorkspaceID(rawValue: UUID()) else { throw FencedGuestRepositoryError.unavailable }
                identity = GuestWorkspaceIdentity(workspaceID: workspace, deviceID: device); repoMode = .createFresh
                guard mkdir(root.path, 0o700) == 0 else { throw FencedGuestRepositoryError.invalidState }
                try RepositoryStorage.prepareDirectory(root, protection: protection)
                try RepositoryStorage.createEmptyFile(root.appendingPathComponent(lockName), protection: protection)
            case .openExistingWorkspace(let workspace, let device):
                identity = GuestWorkspaceIdentity(workspaceID: workspace, deviceID: device); repoMode = .openExisting
                try RepositoryStorage.verifyItem(root, directory: true, protection: protection)
            }
            let lock = root.appendingPathComponent(lockName)
            try RepositoryStorage.verifyItem(lock, directory: false, protection: protection)
            fd = Darwin.open(lock.path, O_RDWR | O_NOFOLLOW | O_CLOEXEC)
            guard fd >= 0 else { throw FencedGuestRepositoryError.unavailable }
            var held = stat(), path = stat()
            guard fstat(fd, &held) == 0, lstat(lock.path, &path) == 0,
                  (held.st_mode & S_IFMT) == S_IFREG, held.st_nlink == 1,
                  held.st_dev == path.st_dev, held.st_ino == path.st_ino else { throw FencedGuestRepositoryError.invalidState }
            guard flock(fd, LOCK_EX | LOCK_NB) == 0 else { throw FencedGuestRepositoryError.busy }
            let owner = V3Storage(root: root, lease: fd, protection: protection)
            if repoMode == .createFresh {
                guard try RepositoryStorage.names(root) == [lockName] else { throw FencedGuestRepositoryError.invalidState }
                try RepositoryStorage.writeNewFile(root.appendingPathComponent(readyName), data: owner.ready(identity), protection: protection)
                let storage = root.appendingPathComponent(storageName, isDirectory: true)
                guard mkdir(storage.path, 0o700) == 0 else { throw FencedGuestRepositoryError.unavailable }
                try RepositoryStorage.prepareDirectory(storage, protection: protection)
                try owner.sync(root); try owner.sync(root.deletingLastPathComponent())
            } else {
                // Reject fence/partial state before opening SwiftData or making copies.
                try owner.verifyReady(identity)
            }
            // The nested engine retains its container and repository flock until
            // exit, including some failure cases. Retain this outer lease first.
            V3OwnerLifetime.retain(fd); retained = true
            let folder = root.appendingPathComponent(storageName, isDirectory: true).appendingPathComponent("store", isDirectory: true)
            let repository = try GuestLocalRepository(controlledDirectory: folder, identity: identity, mode: repoMode, protection: protection)
            try owner.verifyReady(identity)
            if repoMode == .createFresh {
                try owner.sync(root.appendingPathComponent(storageName, isDirectory: true))
                try owner.sync(root)
            }
            return (identity, owner, repository)
        } catch let error as FencedGuestRepositoryError { throw error }
        catch let error as GuestRepositoryError {
            if error == .busy { throw FencedGuestRepositoryError.busy }
            throw FencedGuestRepositoryError.unavailable
        } catch { throw FencedGuestRepositoryError.unavailable }
    }
    private func ready(_ identity: GuestWorkspaceIdentity) -> Data {
        Data("fenced-guest-workspace:3\nworkspace:\(identity.workspaceID.rawValue.uuidString.lowercased())\ndevice:\(identity.deviceID.rawValue.uuidString.lowercased())\n".utf8)
    }
    private func active(_ identity: GuestWorkspaceIdentity, operation: UUID) -> Data {
        Data("fenced-guest-reset-intent:1\nworkspace:\(identity.workspaceID.rawValue.uuidString.lowercased())\ndevice:\(identity.deviceID.rawValue.uuidString.lowercased())\noperation:\(operation.uuidString.lowercased())\n".utf8)
    }
    static func valid(_ id: UUID) -> Bool {
        let bytes = withUnsafeBytes(of: id.uuid) { Array($0) }
        return bytes[6] & 0xf0 == 0x40 && bytes[8] & 0xc0 == 0x80
    }
    func verifyReady(_ identity: GuestWorkspaceIdentity) throws {
        switch try observedResetState(identity) {
        case .noIntentMarkerObserved: return
        case .recorded: throw FencedGuestRepositoryError.fenced
        case .pendingNeedsReview: throw FencedGuestRepositoryError.uncertain
        }
    }
    private func observedResetState(_ identity: GuestWorkspaceIdentity) throws -> V3ResetIntentStatus {
        do {
            try RepositoryStorage.verifyItem(root, directory: true, protection: protection)
            let lock = root.appendingPathComponent(Self.lockName)
            try RepositoryStorage.verifyItem(lock, directory: false, protection: protection)
            var held = stat(), path = stat()
            guard fstat(lease, &held) == 0, lstat(lock.path, &path) == 0, held.st_dev == path.st_dev,
                  held.st_ino == path.st_ino, held.st_nlink == 1 else { throw FencedGuestRepositoryError.invalidState }
            let entries = try RepositoryStorage.names(root)
            let required: Set<String> = [Self.lockName, Self.readyName, Self.storageName]
            guard entries.isSuperset(of: required), entries.isSubset(of: required.union([Self.pendingName, Self.activeName])) else {
                throw FencedGuestRepositoryError.invalidState
            }
            for name in entries where name != Self.storageName {
                try RepositoryStorage.verifyItem(root.appendingPathComponent(name), directory: false, protection: protection)
            }
            guard try RepositoryStorage.readBounded(root.appendingPathComponent(Self.readyName), limit: 256) == ready(identity) else {
                throw FencedGuestRepositoryError.invalidState
            }
            let storage = root.appendingPathComponent(Self.storageName, isDirectory: true)
            try RepositoryStorage.verifyItem(storage, directory: true, protection: protection)
            let sub = try RepositoryStorage.names(storage)
            guard sub.contains("store"), sub.isSubset(of: ["store", "GuestRepositoryPreflightV2"]) else { throw FencedGuestRepositoryError.invalidState }
            try RepositoryStorage.verifyItem(storage.appendingPathComponent("store", isDirectory: true), directory: true, protection: protection)
            if sub.contains("GuestRepositoryPreflightV2") {
                try RepositoryStorage.verifyItem(storage.appendingPathComponent("GuestRepositoryPreflightV2", isDirectory: true), directory: true, protection: protection)
            }
            guard !(entries.contains(Self.pendingName) && entries.contains(Self.activeName)) else {
                throw FencedGuestRepositoryError.invalidState
            }
            if entries.contains(Self.pendingName) { return .pendingNeedsReview }
            if entries.contains(Self.activeName) {
                let bytes = try RepositoryStorage.readBounded(root.appendingPathComponent(Self.activeName), limit: 256)
                guard let text = String(data: bytes, encoding: .utf8) else { throw FencedGuestRepositoryError.invalidState }
                let lines = text.split(separator: "\n", omittingEmptySubsequences: false)
                guard lines.count == 5, lines[4].isEmpty, lines[3].hasPrefix("operation:"),
                      let id = UUID(uuidString: String(lines[3].dropFirst("operation:".count))), Self.valid(id), bytes == active(identity, operation: id) else {
                    throw FencedGuestRepositoryError.invalidState
                }
                return .recorded(operationID: id)
            }
            return .noIntentMarkerObserved
        } catch let error as FencedGuestRepositoryError { throw error }
        catch { throw FencedGuestRepositoryError.unavailable }
    }
    static func inspectLocalReset(root: URL, identity: GuestWorkspaceIdentity, protection: RepositoryProtection,
                                  signal: (V3StatusBoundaryInternal) -> Void) throws -> V3ResetIntentStatus {
        do {
            try RepositoryStorage.verifyItem(root, directory: true, protection: protection)
            let ownerFD = try acquireExisting(root.appendingPathComponent(lockName), protection: protection)
            defer { _ = flock(ownerFD, LOCK_UN); _ = Darwin.close(ownerFD) }
            signal(.afterOwnerLock)
            let owner = V3Storage(root: root, lease: ownerFD, protection: protection)
            let before = try owner.observedResetState(identity)
            let store = root.appendingPathComponent(storageName, isDirectory: true).appendingPathComponent("store", isDirectory: true)
            let repositoryFD = try acquireExisting(store.appendingPathComponent(RepositoryStorage.lockName), protection: protection)
            defer { _ = flock(repositoryFD, LOCK_UN); _ = Darwin.close(repositoryFD) }
            signal(.afterRepositoryLock)
            // Verify marker and file protection/layout only; do not open SQLite.
            try RepositoryStorage.verifyStore(store, identity: identity, protection: protection)
            guard try owner.observedResetState(identity) == before else { throw FencedGuestRepositoryError.invalidState }
            return before
        } catch let error as FencedGuestRepositoryError { throw error }
        catch { throw FencedGuestRepositoryError.unavailable }
    }
    private static func acquireExisting(_ url: URL, protection: RepositoryProtection) throws -> Int32 {
        try RepositoryStorage.verifyItem(url, directory: false, protection: protection)
        let fd = Darwin.open(url.path, O_RDWR | O_NOFOLLOW | O_CLOEXEC)
        guard fd >= 0 else { throw FencedGuestRepositoryError.unavailable }
        var opened = stat(), path = stat()
        guard fstat(fd, &opened) == 0, lstat(url.path, &path) == 0,
              (opened.st_mode & S_IFMT) == S_IFREG, opened.st_nlink == 1,
              opened.st_dev == path.st_dev, opened.st_ino == path.st_ino else {
            _ = Darwin.close(fd); throw FencedGuestRepositoryError.invalidState
        }
        guard flock(fd, LOCK_EX | LOCK_NB) == 0 else { _ = Darwin.close(fd); throw FencedGuestRepositoryError.busy }
        return fd
    }
    func record(_ operation: UUID, identity: GuestWorkspaceIdentity, failure: V3IntentFailure?,
                signal: (V3IntentFailure) -> Void) throws {
        var attempted = false
        do {
            let pending = root.appendingPathComponent(Self.pendingName)
            let fd = Darwin.open(pending.path, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0o600)
            guard fd >= 0 else { throw FencedGuestRepositoryError.unavailable }
            attempted = true
            defer { _ = Darwin.close(fd) }
            try RepositoryStorage.exclude(pending)
            try RepositoryStorage.verifyItem(pending, directory: false, protection: protection)
            signal(.afterPendingCreation)
            if failure == .afterPendingCreation { throw FencedGuestRepositoryError.indeterminate }
            let data = active(identity, operation: operation)
            try data.withUnsafeBytes { bytes in
                var offset = 0
                while offset < bytes.count {
                    let count = Darwin.write(fd, bytes.baseAddress!.advanced(by: offset), bytes.count - offset)
                    guard count > 0 else { throw FencedGuestRepositoryError.indeterminate }
                    offset += count
                }
            }
            guard fsync(fd) == 0 else { throw FencedGuestRepositoryError.indeterminate }
            signal(.afterPendingWrite)
            if failure == .afterPendingWrite { throw FencedGuestRepositoryError.indeterminate }
            try RepositoryStorage.verifyItem(pending, directory: false, protection: protection)
            try sync(root)
            signal(.afterPendingSync)
            if failure == .afterPendingSync { throw FencedGuestRepositoryError.indeterminate }
            guard renamex_np(pending.path, root.appendingPathComponent(Self.activeName).path, UInt32(RENAME_EXCL)) == 0 else {
                throw FencedGuestRepositoryError.indeterminate
            }
            signal(.afterRename)
            if failure == .afterRename { throw FencedGuestRepositoryError.indeterminate }
            try sync(root)
            signal(.afterDirectorySync)
            if failure == .afterDirectorySync { throw FencedGuestRepositoryError.indeterminate }
            do { try verifyReady(identity); throw FencedGuestRepositoryError.indeterminate }
            catch FencedGuestRepositoryError.fenced { return }
        } catch {
            if attempted { throw FencedGuestRepositoryError.indeterminate }
            if let error = error as? FencedGuestRepositoryError { throw error }
            throw FencedGuestRepositoryError.unavailable
        }
    }
    private func sync(_ directory: URL) throws {
        let fd = Darwin.open(directory.path, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
        guard fd >= 0 else { throw FencedGuestRepositoryError.unavailable }
        defer { _ = Darwin.close(fd) }
        guard fsync(fd) == 0 else { throw FencedGuestRepositoryError.unavailable }
    }
}
