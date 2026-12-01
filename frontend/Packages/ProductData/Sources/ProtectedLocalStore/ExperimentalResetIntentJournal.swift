import Darwin
import Foundation

/// This journal records only an experimental local intent. It is not an
/// authoritative erasure fence and does not block access to any repository.
public enum ExperimentalResetIntentError: Error, Equatable, Sendable {
    case unavailable, busy, invalidState, uncertain, indeterminate, conflictingOperation
}

public enum ExperimentalResetIntentState: Equatable, Sendable {
    case notRecorded
    case recorded(operationID: UUID)
}
public enum ExperimentalResetIntentResult: Equatable, Sendable { case recorded, alreadyRecorded }

#if DEBUG
public enum ExperimentalResetIntentFailure: Sendable {
    case afterDirectory, afterLock, afterReady, afterInitialDirectorySync
    case afterPendingCreation, afterPendingWrite, afterPendingSync, afterRename, afterDirectorySync
}
private typealias ResetIntentFailure = ExperimentalResetIntentFailure
#else
private enum ResetIntentFailure {
    case afterDirectory, afterLock, afterReady, afterInitialDirectorySync
    case afterPendingCreation, afterPendingWrite, afterPendingSync, afterRename, afterDirectorySync
}
#endif

/// An isolated, content-free reset-intent persistence experiment. It does not
/// delete records, prevent repository access, represent a server generation or
/// authorize recovery cleanup. There is deliberately no clear/completion API.
public struct ExperimentalResetIntentJournal: Sendable {
    private let directory: URL
    private let repository: URL
    private let identity: GuestWorkspaceIdentity
    private let protection: RepositoryProtection
    #if DEBUG
    private let boundary: (@Sendable (ExperimentalResetIntentFailure) -> Void)?
    #endif
    private static let lockName = ".intent.lock"
    private static let readyName = "ready.version"
    private static let pendingName = "intent.pending"
    private static let activeName = "intent.active"

    /// Uses only the fixed, private application-support locations on iOS.
    public init(identity: GuestWorkspaceIdentity) throws {
        #if os(iOS)
        do {
            let home = URL(fileURLWithPath: NSHomeDirectory(), isDirectory: true).resolvingSymlinksInPath()
            let support = try FileManager.default.url(for: .applicationSupportDirectory, in: .userDomainMask,
                                                       appropriateFor: nil, create: true).resolvingSymlinksInPath()
            guard support.pathComponents == home.appendingPathComponent("Library/Application Support", isDirectory: true).pathComponents else {
                throw ExperimentalResetIntentError.invalidState
            }
            directory = support.appendingPathComponent("ExperimentalResetIntentV1", isDirectory: true)
            repository = support.appendingPathComponent("GuestLocalRepositoryV2", isDirectory: true)
            self.identity = identity; protection = .platform
            #if DEBUG
            boundary = nil
            #endif
        } catch let error as ExperimentalResetIntentError { throw error }
        catch { throw ExperimentalResetIntentError.unavailable }
        #else
        throw ExperimentalResetIntentError.unavailable
        #endif
    }

    #if DEBUG
    /// Only the protection verifier can be replaced; filesystem type, link and
    /// backup-exclusion checks remain active. Both paths must be temp descendants.
    public init(syntheticDirectory: URL, syntheticRepository: URL, identity: GuestWorkspaceIdentity,
                protectionCheck: @escaping @Sendable (URL) throws -> Void,
                boundary: (@Sendable (ExperimentalResetIntentFailure) -> Void)? = nil) throws {
        let base = URL(fileURLWithPath: NSTemporaryDirectory(), isDirectory: true).standardizedFileURL
        func checked(_ value: URL) throws -> URL {
            let candidate = value.standardizedFileURL
            guard candidate.pathComponents.count > base.pathComponents.count,
                  Array(candidate.pathComponents.prefix(base.pathComponents.count)) == base.pathComponents else {
                throw ExperimentalResetIntentError.invalidState
            }
            var current = base
            for component in candidate.pathComponents.dropFirst(base.pathComponents.count).dropLast() {
                current.appendPathComponent(component, isDirectory: true)
                var info = stat()
                guard lstat(current.path, &info) == 0, (info.st_mode & S_IFMT) == S_IFDIR else {
                    throw ExperimentalResetIntentError.invalidState
                }
            }
            return candidate
        }
        directory = try checked(syntheticDirectory); repository = try checked(syntheticRepository)
        let journalParts = directory.pathComponents, repositoryParts = repository.pathComponents
        guard !journalParts.starts(with: repositoryParts), !repositoryParts.starts(with: journalParts) else {
            throw ExperimentalResetIntentError.invalidState
        }
        self.identity = identity; protection = .synthetic(protectionCheck)
        self.boundary = boundary
    }
    #endif

    /// Explicitly creates a new journal; missing storage is never interpreted as
    /// a clear state by inspect or record, and existing/partial roots are not adopted.
    public func createFresh() throws { try create(failure: nil) }
    /// Reports only this journal's state, not access control or deletion status.
    public func inspect() throws -> ExperimentalResetIntentState { try inspectInternal() }
    /// Requires the actual V2 repository's exclusive lock until the intent is
    /// durably written. A live repository owner therefore makes this busy.
    public func recordIntent(operationID: UUID) throws -> ExperimentalResetIntentResult {
        try record(operationID: operationID, failure: nil)
    }
    #if DEBUG
    public func createFresh(injecting failure: ExperimentalResetIntentFailure) throws { try create(failure: failure) }
    public func recordIntent(operationID: UUID, injecting failure: ExperimentalResetIntentFailure) throws -> ExperimentalResetIntentResult {
        try record(operationID: operationID, failure: failure)
    }
    #endif

    private var ready: Data {
        Data("experimental-reset-intent:1\nworkspace:\(identity.workspaceID.rawValue.uuidString.lowercased())\ndevice:\(identity.deviceID.rawValue.uuidString.lowercased())\n".utf8)
    }
    private func active(_ operationID: UUID) -> Data {
        Data("experimental-reset-intent-operation:1\nworkspace:\(identity.workspaceID.rawValue.uuidString.lowercased())\ndevice:\(identity.deviceID.rawValue.uuidString.lowercased())\noperation:\(operationID.uuidString.lowercased())\n".utf8)
    }

    private func create(failure: ResetIntentFailure?) throws {
        var published = false
        do {
            guard mkdir(directory.path, 0o700) == 0 else { throw ExperimentalResetIntentError.invalidState }
            try RepositoryStorage.prepareDirectory(directory, protection: protection)
            signal(.afterDirectory)
            if failure == .afterDirectory { throw ExperimentalResetIntentError.unavailable }
            try RepositoryStorage.createEmptyFile(directory.appendingPathComponent(Self.lockName), protection: protection)
            let fd = try acquire(directory.appendingPathComponent(Self.lockName))
            defer { _ = flock(fd, LOCK_UN); _ = Darwin.close(fd) }
            signal(.afterLock)
            if failure == .afterLock { throw ExperimentalResetIntentError.unavailable }
            guard try RepositoryStorage.names(directory) == [Self.lockName] else { throw ExperimentalResetIntentError.invalidState }
            published = true
            try RepositoryStorage.writeNewFile(directory.appendingPathComponent(Self.readyName), data: ready, protection: protection)
            signal(.afterReady)
            if failure == .afterReady { throw ExperimentalResetIntentError.indeterminate }
            try sync(directory); try sync(directory.deletingLastPathComponent())
            signal(.afterInitialDirectorySync)
            if failure == .afterInitialDirectorySync { throw ExperimentalResetIntentError.indeterminate }
            guard try state() == .notRecorded else { throw ExperimentalResetIntentError.indeterminate }
        } catch {
            if published { throw ExperimentalResetIntentError.indeterminate }
            if let known = error as? ExperimentalResetIntentError { throw known }
            throw ExperimentalResetIntentError.unavailable
        }
    }

    private func inspectInternal() throws -> ExperimentalResetIntentState {
        do {
            try RepositoryStorage.verifyItem(directory, directory: true, protection: protection)
            let fd = try acquire(directory.appendingPathComponent(Self.lockName))
            defer { _ = flock(fd, LOCK_UN); _ = Darwin.close(fd) }
            return try state()
        } catch let error as ExperimentalResetIntentError { throw error }
        catch { throw ExperimentalResetIntentError.unavailable }
    }

    private func record(operationID: UUID, failure: ResetIntentFailure?) throws -> ExperimentalResetIntentResult {
        var intentAttempted = false
        do {
            guard valid(operationID) else { throw ExperimentalResetIntentError.invalidState }
            try RepositoryStorage.verifyItem(directory, directory: true, protection: protection)
            let journalFD = try acquire(directory.appendingPathComponent(Self.lockName))
            defer { _ = flock(journalFD, LOCK_UN); _ = Darwin.close(journalFD) }
            let previous = try state()
            try RepositoryStorage.verifyItem(repository, directory: true, protection: protection)
            let repoFD = try acquire(repository.appendingPathComponent(RepositoryStorage.lockName))
            defer { _ = flock(repoFD, LOCK_UN); _ = Darwin.close(repoFD) }
            do { try RepositoryStorage.verifyStore(repository, identity: identity, protection: protection) }
            catch { throw ExperimentalResetIntentError.invalidState }
            switch previous {
            case .recorded(let existing):
                guard existing == operationID else { throw ExperimentalResetIntentError.conflictingOperation }
                return .alreadyRecorded
            case .notRecorded: break
            }
            let pending = directory.appendingPathComponent(Self.pendingName)
            let descriptor = Darwin.open(pending.path, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0o600)
            guard descriptor >= 0 else { throw ExperimentalResetIntentError.unavailable }
            intentAttempted = true
            defer { _ = Darwin.close(descriptor) }
            try RepositoryStorage.exclude(pending)
            try RepositoryStorage.verifyItem(pending, directory: false, protection: protection)
            signal(.afterPendingCreation)
            if failure == .afterPendingCreation { throw ExperimentalResetIntentError.indeterminate }
            let data = active(operationID)
            try data.withUnsafeBytes { raw in
                var offset = 0
                while offset < raw.count {
                    let count = Darwin.write(descriptor, raw.baseAddress!.advanced(by: offset), raw.count - offset)
                    guard count > 0 else { throw ExperimentalResetIntentError.indeterminate }
                    offset += count
                }
            }
            guard fsync(descriptor) == 0 else { throw ExperimentalResetIntentError.indeterminate }
            signal(.afterPendingWrite)
            if failure == .afterPendingWrite { throw ExperimentalResetIntentError.indeterminate }
            try RepositoryStorage.verifyItem(pending, directory: false, protection: protection)
            try sync(directory)
            signal(.afterPendingSync)
            if failure == .afterPendingSync { throw ExperimentalResetIntentError.indeterminate }
            let target = directory.appendingPathComponent(Self.activeName)
            guard renamex_np(pending.path, target.path, UInt32(RENAME_EXCL)) == 0 else { throw ExperimentalResetIntentError.indeterminate }
            signal(.afterRename)
            if failure == .afterRename { throw ExperimentalResetIntentError.indeterminate }
            try sync(directory)
            signal(.afterDirectorySync)
            if failure == .afterDirectorySync { throw ExperimentalResetIntentError.indeterminate }
            guard try state() == .recorded(operationID: operationID) else { throw ExperimentalResetIntentError.indeterminate }
            return .recorded
        } catch {
            if intentAttempted { throw ExperimentalResetIntentError.indeterminate }
            if let known = error as? ExperimentalResetIntentError { throw known }
            throw ExperimentalResetIntentError.unavailable
        }
    }

    private func state() throws -> ExperimentalResetIntentState {
        try RepositoryStorage.verifyItem(directory, directory: true, protection: protection)
        let entries = try RepositoryStorage.names(directory)
        let required: Set<String> = [Self.lockName, Self.readyName]
        let allowed = required.union([Self.pendingName, Self.activeName])
        guard entries.isSuperset(of: required), entries.isSubset(of: allowed) else { throw ExperimentalResetIntentError.invalidState }
        for name in entries { try RepositoryStorage.verifyItem(directory.appendingPathComponent(name), directory: false, protection: protection) }
        guard try RepositoryStorage.readBounded(directory.appendingPathComponent(Self.readyName), limit: 256) == ready else {
            throw ExperimentalResetIntentError.invalidState
        }
        guard !entries.contains(Self.pendingName) else { throw ExperimentalResetIntentError.uncertain }
        guard entries.contains(Self.activeName) else { return .notRecorded }
        let bytes = try RepositoryStorage.readBounded(directory.appendingPathComponent(Self.activeName), limit: 256)
        guard let text = String(data: bytes, encoding: .utf8) else { throw ExperimentalResetIntentError.invalidState }
        let parts = text.split(separator: "\n", omittingEmptySubsequences: false)
        guard parts.count == 5, parts[4].isEmpty, parts[3].hasPrefix("operation:"),
              let id = UUID(uuidString: String(parts[3].dropFirst("operation:".count))), valid(id), bytes == active(id) else {
            throw ExperimentalResetIntentError.invalidState
        }
        return .recorded(operationID: id)
    }

    private func acquire(_ url: URL) throws -> Int32 {
        try RepositoryStorage.verifyItem(url, directory: false, protection: protection)
        let fd = Darwin.open(url.path, O_RDWR | O_NOFOLLOW | O_CLOEXEC)
        guard fd >= 0 else { throw ExperimentalResetIntentError.unavailable }
        var opened = stat(), path = stat()
        guard fstat(fd, &opened) == 0, lstat(url.path, &path) == 0,
              (opened.st_mode & S_IFMT) == S_IFREG, opened.st_nlink == 1,
              opened.st_dev == path.st_dev, opened.st_ino == path.st_ino else {
            _ = Darwin.close(fd); throw ExperimentalResetIntentError.invalidState
        }
        guard flock(fd, LOCK_EX | LOCK_NB) == 0 else { _ = Darwin.close(fd); throw ExperimentalResetIntentError.busy }
        return fd
    }
    private func sync(_ url: URL) throws {
        let fd = Darwin.open(url.path, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
        guard fd >= 0 else { throw ExperimentalResetIntentError.unavailable }
        defer { _ = Darwin.close(fd) }
        guard fsync(fd) == 0 else { throw ExperimentalResetIntentError.unavailable }
    }
    private func signal(_ point: ResetIntentFailure) {
        #if DEBUG
        boundary?(point)
        #endif
    }
    private func valid(_ id: UUID) -> Bool {
        let bytes = withUnsafeBytes(of: id.uuid) { Array($0) }
        return bytes[6] & 0xf0 == 0x40 && bytes[8] & 0xc0 == 0x80
    }
}
