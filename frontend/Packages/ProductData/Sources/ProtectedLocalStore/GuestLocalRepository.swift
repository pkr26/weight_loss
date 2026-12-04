import CoreData
import CryptoKit
import Darwin
import DomainTypes
import Foundation
import SQLite3
import SwiftData
import Synchronization

public enum GuestRepositoryError: Error, Equatable, Sendable {
    case unavailable, busy, invalidState, unsupportedVersion, identityMismatch
    case unsupportedScope, invalidPayload, conflictingCommand, indeterminate
}
public enum GuestRepositoryOpenMode: Sendable { case createFresh, openExisting }

/// A bounded local-only opaque record; this is not a clinical or sync schema.
public struct GuestLocalRecord: Equatable, Sendable {
    public let workspaceID: WorkspaceID
    public let recordID: RecordID
    public let schemaVersion: Int
    public let revision: Int64
    public let payload: Data
    public let updatedAt: Instant
}

/// Current committed records, ordered by their latest revision.
public struct GuestWorkspaceReadSnapshot: Equatable, Sendable {
    public let workspaceID: WorkspaceID
    public let revision: Int64?
    public let records: [GuestLocalRecord]
}

public struct GuestLocalMutation: Sendable {
    public let metadata: LocalCommandMetadata
    public let recordID: RecordID
    public let payload: Data
    public init(metadata: LocalCommandMetadata, recordID: RecordID, payload: Data) {
        self.metadata = metadata; self.recordID = recordID; self.payload = payload
    }
}
public enum GuestLocalReceiptStatus: Equatable, Sendable { case applied, alreadyApplied }
/// Opaque replay facts; obtain the current record separately using `read`.
public struct GuestLocalMutationResult: Equatable, Sendable {
    public let workspaceID: WorkspaceID
    public let commandID: CommandID
    public let recordID: RecordID
    public let revision: Int64
    public let status: GuestLocalReceiptStatus
}
#if DEBUG
public enum GuestRepositoryFailure: Sendable { case afterRecord, afterReceipt, beforeSave, afterSave }
#endif

enum GuestRepositorySchemaV2: VersionedSchema {
    static let versionIdentifier = Schema.Version(2, 0, 0)
    static var models: [any PersistentModel.Type] { [Record.self, Receipt.self, RevisionClock.self] }
    @Model final class RevisionClock {
        @Attribute(.unique) var key: String
        var value: Int64
        init(value: Int64) { self.key = "workspace"; self.value = value }
    }
    @Model final class Record {
        @Attribute(.unique) var recordID: String
        var workspaceID: String
        var schemaVersion: Int
        var revision: Int64
        var payload: Data
        var updatedAt: Int64
        init(recordID: String, workspaceID: String, revision: Int64, payload: Data, updatedAt: Int64) {
            self.recordID = recordID; self.workspaceID = workspaceID; self.schemaVersion = 1
            self.revision = revision; self.payload = payload; self.updatedAt = updatedAt
        }
    }
    @Model final class Receipt {
        @Attribute(.unique) var commandID: String
        var workspaceID: String
        var fingerprint: Data
        var digestVersion: Int
        var recordID: String
        var resultRevision: Int64
        var status: String
        init(commandID: String, workspaceID: String, fingerprint: Data, recordID: String,
             resultRevision: Int64) {
            self.commandID = commandID; self.workspaceID = workspaceID; self.fingerprint = fingerprint
            self.digestVersion = 1; self.recordID = recordID; self.resultRevision = resultRevision
            self.status = "applied"
        }
    }
}
enum RepositoryProtection: Sendable {
    case platform
    #if DEBUG
    case synthetic(@Sendable (URL) throws -> Void)
    #endif
}
enum RepositoryLifetime {
    private static let locks = Mutex<[Int32]>([])
    private static let containers = Mutex<[ModelContainer]>([])
    static func retain(_ fd: Int32) { locks.withLock { $0.append(fd) } }
    static func retain(_ container: ModelContainer) { containers.withLock { $0.append(container) } }
}

/// One actor and one protected store per guest workspace/installation.
/// This repository is not yet integrated with user health flows.
public actor GuestLocalRepository {
    private let container: ModelContainer
    private let identity: GuestWorkspaceIdentity
    private let directory: URL
    private let protection: RepositoryProtection
    private var invalidated = false

    /// Package-internal construction for an explicitly isolated V3 owner.
    /// The owner controls the namespace and must enforce its own lifecycle gate.
    init(controlledDirectory folder: URL, identity: GuestWorkspaceIdentity,
         mode: GuestRepositoryOpenMode, protection: RepositoryProtection) throws {
        container = try RepositoryStorage.open(folder: folder, identity: identity, mode: mode,
                                               protection: protection, allowsSave: true,
                                               validateRecordsBeforeOpen: true)
        self.identity = identity; directory = folder; self.protection = protection
    }

    public init(identity: GuestWorkspaceIdentity, mode: GuestRepositoryOpenMode) throws {
        #if os(iOS)
        do {
            let home = URL(fileURLWithPath: NSHomeDirectory(), isDirectory: true).resolvingSymlinksInPath()
            let support = try FileManager.default.url(for: .applicationSupportDirectory, in: .userDomainMask,
                                                      appropriateFor: nil, create: true).resolvingSymlinksInPath()
            guard support.pathComponents == home.appendingPathComponent("Library/Application Support", isDirectory: true).pathComponents else {
                throw GuestRepositoryError.invalidState
            }
            let folder = support.appendingPathComponent("GuestLocalRepositoryV2", isDirectory: true)
            container = try RepositoryStorage.open(folder: folder, identity: identity, mode: mode, protection: .platform, allowsSave: true)
            self.identity = identity; directory = folder; protection = .platform
        } catch let error as GuestRepositoryError { throw error }
        catch { throw GuestRepositoryError.unavailable }
        #else
        throw GuestRepositoryError.unavailable
        #endif
    }
    #if DEBUG
    public init(syntheticDirectory: URL, identity: GuestWorkspaceIdentity, mode: GuestRepositoryOpenMode,
                allowsSave: Bool = true, protectionCheck: @escaping @Sendable (URL) throws -> Void) throws {
        let root = URL(fileURLWithPath: NSTemporaryDirectory(), isDirectory: true).resolvingSymlinksInPath()
        let folder = syntheticDirectory.standardizedFileURL.resolvingSymlinksInPath()
        guard folder.pathComponents.count > root.pathComponents.count,
              Array(folder.pathComponents.prefix(root.pathComponents.count)) == root.pathComponents else {
            throw GuestRepositoryError.invalidState
        }
        let check = RepositoryProtection.synthetic(protectionCheck)
        container = try RepositoryStorage.open(folder: folder, identity: identity, mode: mode, protection: check, allowsSave: allowsSave)
        self.identity = identity; directory = folder; protection = check
    }
    public init(syntheticDirectoryWithPlatformVerifier syntheticDirectory: URL, identity: GuestWorkspaceIdentity,
                mode: GuestRepositoryOpenMode) throws {
        let root = URL(fileURLWithPath: NSTemporaryDirectory(), isDirectory: true).resolvingSymlinksInPath()
        let folder = syntheticDirectory.standardizedFileURL.resolvingSymlinksInPath()
        guard folder.pathComponents.count > root.pathComponents.count,
              Array(folder.pathComponents.prefix(root.pathComponents.count)) == root.pathComponents else {
            throw GuestRepositoryError.invalidState
        }
        container = try RepositoryStorage.open(folder: folder, identity: identity, mode: mode, protection: .platform, allowsSave: true)
        self.identity = identity; directory = folder; protection = .platform
    }
    #endif

    public func read(_ recordID: RecordID) throws -> GuestLocalRecord? {
        try readValidated { state in
            try state.records.first { $0.recordID == Self.text(recordID.rawValue) }
                .map { try Self.record($0, workspaceID: identity.workspaceID) }
        }
    }

    func readSnapshot() throws -> GuestWorkspaceReadSnapshot {
        try readValidated { state in
            let records = try state.records.sorted { $0.revision < $1.revision }
                .map { try Self.record($0, workspaceID: identity.workspaceID) }
            return GuestWorkspaceReadSnapshot(workspaceID: identity.workspaceID,
                                              revision: state.clock?.value, records: records)
        }
    }

    private func readValidated<Result>(_ project: (ValidatedState) throws -> Result) throws -> Result {
        try verify()
        let before: Set<String>
        do { before = try RepositoryStorage.names(directory) }
        catch { invalidated = true; throw GuestRepositoryError.unavailable }
        do {
            let context = ModelContext(container); context.autosaveEnabled = false
            let state = try Self.validatedState(context, identity: identity)
            let result = try project(state)
            try RepositoryStorage.excludeNewFiles(directory, before: before)
            try RepositoryStorage.verifyStore(directory, identity: identity, protection: protection)
            return result
        } catch {
            // A failed fetch can still cause SwiftData to create sidecars.
            // Check them best-effort before failing this actor closed.
            try? RepositoryStorage.excludeNewFiles(directory, before: before)
            try? RepositoryStorage.verifyStore(directory, identity: identity, protection: protection)
            invalidated = true
            throw (error as? GuestRepositoryError) ?? GuestRepositoryError.unavailable
        }
    }

    public func apply(_ mutation: GuestLocalMutation) throws -> GuestLocalMutationResult { try applyInternal(mutation, failure: nil) }
    #if DEBUG
    public func apply(_ mutation: GuestLocalMutation, injecting failure: GuestRepositoryFailure) throws -> GuestLocalMutationResult {
        try applyInternal(mutation, failure: failure)
    }
    #endif

    private func verify() throws {
        guard !invalidated else { throw GuestRepositoryError.unavailable }
        do { try RepositoryStorage.verifyStore(directory, identity: identity, protection: protection) }
        catch { invalidated = true; throw GuestRepositoryError.unavailable }
    }
    #if DEBUG
    private typealias Failure = GuestRepositoryFailure
    #else
    private enum Failure { case afterRecord, afterReceipt, beforeSave, afterSave }
    #endif
    private func applyInternal(_ mutation: GuestLocalMutation, failure: Failure?) throws -> GuestLocalMutationResult {
        guard mutation.metadata.workspaceID == identity.workspaceID, mutation.metadata.deviceID == identity.deviceID else {
            throw GuestRepositoryError.identityMismatch
        }
        guard mutation.metadata.deliveryScope == .localOnly else { throw GuestRepositoryError.unsupportedScope }
        guard mutation.payload.count <= 4096 else { throw GuestRepositoryError.invalidPayload }
        try verify()
        let before: Set<String>
        do { before = try RepositoryStorage.names(directory) }
        catch { invalidated = true; throw GuestRepositoryError.unavailable }
        let context = ModelContext(container); context.autosaveEnabled = false
        var attempted = false
        do {
            let workspace = Self.text(identity.workspaceID.rawValue)
            let recordID = Self.text(mutation.recordID.rawValue)
            let commandID = Self.text(mutation.metadata.commandID.rawValue)
            let digest = try Self.fingerprint(mutation)
            let state = try Self.validatedState(context, identity: identity)
            let receipts = state.receipts
            if let prior = receipts.first(where: { $0.commandID == commandID }) {
                guard prior.fingerprint == digest else { throw GuestRepositoryError.conflictingCommand }
                try RepositoryStorage.excludeNewFiles(directory, before: before)
                try RepositoryStorage.verifyStore(directory, identity: identity, protection: protection)
                return GuestLocalMutationResult(workspaceID: identity.workspaceID, commandID: mutation.metadata.commandID,
                                                recordID: mutation.recordID, revision: prior.resultRevision, status: .alreadyApplied)
            }
            let rows = state.records
            let revision: Int64
            if let clock = state.clock {
                guard clock.key == "workspace", clock.value > 0, clock.value < Int64.max else { throw GuestRepositoryError.invalidState }
                guard rows.allSatisfy({ $0.revision > 0 && $0.revision <= clock.value }),
                      receipts.allSatisfy({ $0.resultRevision > 0 && $0.resultRevision <= clock.value }) else {
                    throw GuestRepositoryError.invalidState
                }
                clock.value += 1; revision = clock.value
            } else {
                guard rows.isEmpty, receipts.isEmpty else { throw GuestRepositoryError.invalidState }
                revision = 1
                context.insert(GuestRepositorySchemaV2.RevisionClock(value: revision))
            }
            let timestamp = mutation.metadata.occurredAt.millisecondsSince1970
            let row: GuestRepositorySchemaV2.Record
            if let prior = rows.first(where: { $0.recordID == recordID }) {
                guard prior.revision > 0 && prior.revision < revision else { throw GuestRepositoryError.invalidState }
                prior.revision = revision; prior.payload = mutation.payload; prior.updatedAt = timestamp; row = prior
            } else {
                row = GuestRepositorySchemaV2.Record(recordID: recordID, workspaceID: workspace, revision: revision,
                                                     payload: mutation.payload, updatedAt: timestamp)
                context.insert(row)
            }
            if failure == .afterRecord { throw GuestRepositoryError.unavailable }
            context.insert(GuestRepositorySchemaV2.Receipt(commandID: commandID, workspaceID: workspace,
                                                           fingerprint: digest, recordID: recordID, resultRevision: row.revision))
            if failure == .afterReceipt || failure == .beforeSave { throw GuestRepositoryError.unavailable }
            attempted = true
            try context.save()
            if failure == .afterSave { throw GuestRepositoryError.indeterminate }
            try RepositoryStorage.excludeNewFiles(directory, before: before)
            try RepositoryStorage.verifyStore(directory, identity: identity, protection: protection)
            return GuestLocalMutationResult(workspaceID: identity.workspaceID, commandID: mutation.metadata.commandID,
                                            recordID: mutation.recordID, revision: revision, status: .applied)
        } catch {
            context.rollback()
            if attempted {
                // A failed or indeterminate save can also create sidecars.
                // Never mask the uncertain commit result if verification fails.
                try? RepositoryStorage.excludeNewFiles(directory, before: before)
                try? RepositoryStorage.verifyStore(directory, identity: identity, protection: protection)
                invalidated = true
                throw GuestRepositoryError.indeterminate
            }
            do {
                try RepositoryStorage.excludeNewFiles(directory, before: before)
                try RepositoryStorage.verifyStore(directory, identity: identity, protection: protection)
            } catch { invalidated = true; throw GuestRepositoryError.unavailable }
            if let known = error as? GuestRepositoryError { throw known }
            throw GuestRepositoryError.unavailable
        }
    }
    private struct Fingerprint: Encodable {
        let format: String; let workspace: String; let command: String; let device: String
        let occurredAt: Int64; let scope: String; let record: String; let payload: Data
    }
    private static func fingerprint(_ m: GuestLocalMutation) throws -> Data {
        let value = Fingerprint(format: "guest-local-mutation:2", workspace: text(m.metadata.workspaceID.rawValue),
                                command: text(m.metadata.commandID.rawValue), device: text(m.metadata.deviceID.rawValue),
                                occurredAt: m.metadata.occurredAt.millisecondsSince1970, scope: m.metadata.deliveryScope.rawValue,
                                record: text(m.recordID.rawValue), payload: m.payload)
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys, .withoutEscapingSlashes]
        return Data(SHA256.hash(data: try encoder.encode(value)))
    }
    private static func text(_ value: UUID) -> String { value.uuidString.lowercased() }
    private struct ValidatedState {
        let records: [GuestRepositorySchemaV2.Record]
        let receipts: [GuestRepositorySchemaV2.Receipt]
        let clock: GuestRepositorySchemaV2.RevisionClock?
    }
    /// Validate a schema-checked protected candidate without exposing its data.
    /// The caller owns the context/container lifetime and protects its sidecars.
    static func validateRecoveryCandidate(_ context: ModelContext, identity: GuestWorkspaceIdentity) throws {
        _ = try validatedState(context, identity: identity)
    }
    private static func validatedState(_ context: ModelContext, identity: GuestWorkspaceIdentity) throws -> ValidatedState {
        let records = try context.fetch(FetchDescriptor<GuestRepositorySchemaV2.Record>())
        let receipts = try context.fetch(FetchDescriptor<GuestRepositorySchemaV2.Receipt>())
        let clocks = try context.fetch(FetchDescriptor<GuestRepositorySchemaV2.RevisionClock>())
        let workspace = text(identity.workspaceID.rawValue)
        guard clocks.count <= 1, records.allSatisfy({ $0.workspaceID == workspace }),
              receipts.allSatisfy({ $0.workspaceID == workspace }),
              Set(records.map(\.recordID)).count == records.count,
              Set(receipts.map(\.commandID)).count == receipts.count else { throw GuestRepositoryError.invalidState }
        for row in records { _ = try record(row, workspaceID: identity.workspaceID) }
        var revisions = Set<Int64>()
        var latest: [String: GuestRepositorySchemaV2.Receipt] = [:]
        for receipt in receipts {
            guard let uuid = UUID(uuidString: receipt.commandID), uuid.uuidString.lowercased() == receipt.commandID,
                  CommandID(rawValue: uuid) != nil, receipt.fingerprint.count == 32,
                  receipt.digestVersion == 1, receipt.status == "applied", receipt.resultRevision > 0,
                  let recordUUID = UUID(uuidString: receipt.recordID), recordUUID.uuidString.lowercased() == receipt.recordID,
                  RecordID(rawValue: recordUUID) != nil,
                  revisions.insert(receipt.resultRevision).inserted else { throw GuestRepositoryError.invalidState }
            if let prior = latest[receipt.recordID], prior.resultRevision >= receipt.resultRevision { continue }
            latest[receipt.recordID] = receipt
        }
        if let clock = clocks.first {
            guard clock.key == "workspace", clock.value > 0, !records.isEmpty, !receipts.isEmpty,
                  revisions.max() == clock.value, Int64(exactly: revisions.count) == clock.value,
                  latest.count == records.count else { throw GuestRepositoryError.invalidState }
            for row in records {
                guard let last = latest[row.recordID], row.revision == last.resultRevision else {
                    throw GuestRepositoryError.invalidState
                }
                let current = try record(row, workspaceID: identity.workspaceID)
                guard let commandUUID = UUID(uuidString: last.commandID), let commandID = CommandID(rawValue: commandUUID) else {
                    throw GuestRepositoryError.invalidState
                }
                let metadata = LocalCommandMetadata(workspaceID: identity.workspaceID, commandID: commandID,
                                                    deviceID: identity.deviceID, occurredAt: current.updatedAt,
                                                    deliveryScope: .localOnly)
                let reconstructed = GuestLocalMutation(metadata: metadata, recordID: current.recordID, payload: current.payload)
                guard try fingerprint(reconstructed) == last.fingerprint else { throw GuestRepositoryError.invalidState }
            }
        } else if !records.isEmpty || !receipts.isEmpty {
            throw GuestRepositoryError.invalidState
        }
        return ValidatedState(records: records, receipts: receipts, clock: clocks.first)
    }
    private static func record(_ row: GuestRepositorySchemaV2.Record, workspaceID: WorkspaceID) throws -> GuestLocalRecord {
        guard let uuid = UUID(uuidString: row.recordID), uuid.uuidString.lowercased() == row.recordID, let recordID = RecordID(rawValue: uuid),
              let instant = Instant(millisecondsSince1970: row.updatedAt), row.revision > 0,
              row.schemaVersion == 1, row.payload.count <= 4096 else { throw GuestRepositoryError.invalidState }
        return GuestLocalRecord(workspaceID: workspaceID, recordID: recordID, schemaVersion: 1,
                                revision: row.revision, payload: row.payload, updatedAt: instant)
    }
}

enum RepositoryStorage {
    static let lockName = ".guest-repository.lock"
    static let markerName = "repository.version"
    static let storeName = "GuestRepository.sqlite"
    static let allowed: Set<String> = [lockName, markerName, storeName, storeName + "-wal", storeName + "-shm"]
    static let copyNames: Set<String> = ["snapshot.sqlite", "snapshot.sqlite-wal", "snapshot.sqlite-shm"]
    static let referenceNames: Set<String> = ["reference.sqlite", "reference.sqlite-wal", "reference.sqlite-shm"]
    static func names(_ folder: URL) throws -> Set<String> { Set(try FileManager.default.contentsOfDirectory(atPath: folder.path)) }
    static func marker(_ identity: GuestWorkspaceIdentity) -> Data {
        Data("guest-local-repository:2\nworkspace:\(identity.workspaceID.rawValue.uuidString.lowercased())\ndevice:\(identity.deviceID.rawValue.uuidString.lowercased())\n".utf8)
    }
    static func open(folder: URL, identity: GuestWorkspaceIdentity, mode: GuestRepositoryOpenMode,
                     protection: RepositoryProtection, allowsSave: Bool,
                     validateRecordsBeforeOpen: Bool = false) throws -> ModelContainer {
        var lock: Int32 = -1
        var retained = false
        defer { if lock >= 0 && !retained { _ = flock(lock, LOCK_UN); _ = Darwin.close(lock) } }
        do {
            if mode == .createFresh {
                let prior = folder.deletingLastPathComponent().appendingPathComponent("GuestLocalRepositoryV1", isDirectory: true)
                if prior.standardizedFileURL != folder.standardizedFileURL {
                    var priorInfo = stat()
                    if lstat(prior.path, &priorInfo) == 0 { throw GuestRepositoryError.unsupportedVersion }
                    guard errno == ENOENT else { throw GuestRepositoryError.unavailable }
                }
                guard mkdir(folder.path, 0o700) == 0 else {
                    throw errno == EEXIST ? GuestRepositoryError.invalidState : GuestRepositoryError.unavailable
                }
                try prepareDirectory(folder, protection: protection)
            }
            try verifyItem(folder, directory: true, protection: protection)
            let lockURL = folder.appendingPathComponent(lockName)
            if mode == .createFresh {
                try createEmptyFile(lockURL, protection: protection)
            } else {
                try verifyItem(lockURL, directory: false, protection: protection)
            }
            lock = Darwin.open(lockURL.path, O_RDWR | O_NOFOLLOW | O_CLOEXEC)
            guard lock >= 0 else { throw GuestRepositoryError.unavailable }
            var info = stat()
            guard fstat(lock, &info) == 0, (info.st_mode & S_IFMT) == S_IFREG, info.st_nlink == 1 else {
                throw GuestRepositoryError.invalidState
            }
            guard flock(lock, LOCK_EX | LOCK_NB) == 0 else { throw GuestRepositoryError.busy }
            if mode == .createFresh {
                guard try names(folder) == [lockName] else { throw GuestRepositoryError.invalidState }
                try writeNewFile(folder.appendingPathComponent(markerName), data: marker(identity), protection: protection)
            } else {
                try verifyStore(folder, identity: identity, protection: protection)
                let store = folder.appendingPathComponent(storeName)
                guard (try FileManager.default.attributesOfItem(atPath: store.path)[.size] as? NSNumber)?.uint64Value ?? 0 > 0 else {
                    throw GuestRepositoryError.invalidState
                }
                try preflight(folder: folder, protection: protection,
                              validateRecordsFor: validateRecordsBeforeOpen ? identity : nil)
            }
            let before = try names(folder)
            let schema = Schema(versionedSchema: GuestRepositorySchemaV2.self)
            let url = folder.appendingPathComponent(storeName)
            let config = ModelConfiguration("GuestLocalRepositoryV2", schema: schema, url: url,
                                            allowsSave: allowsSave, cloudKitDatabase: .none)
            guard config.url.standardizedFileURL == url.standardizedFileURL,
                  config.groupAppContainerIdentifier == nil, config.cloudKitContainerIdentifier == nil else {
                throw GuestRepositoryError.invalidState
            }
            RepositoryLifetime.retain(lock); retained = true
            let container = try ModelContainer(for: schema, configurations: [config])
            RepositoryLifetime.retain(container)
            try excludeNewFiles(folder, before: before)
            try verifyStore(folder, identity: identity, protection: protection)
            return container
        } catch let error as GuestRepositoryError { throw error }
        catch { throw GuestRepositoryError.unavailable }
    }
    static func verifyStore(_ folder: URL, identity: GuestWorkspaceIdentity, protection: RepositoryProtection) throws {
        try verifyItem(folder, directory: true, protection: protection)
        let current = try names(folder)
        guard current.isSubset(of: allowed), current.contains(lockName), current.contains(markerName), current.contains(storeName) else {
            throw GuestRepositoryError.invalidState
        }
        for name in current { try verifyItem(folder.appendingPathComponent(name), directory: false, protection: protection) }
        let data = try readBounded(folder.appendingPathComponent(markerName), limit: 256)
        guard let text = String(data: data, encoding: .utf8) else { throw GuestRepositoryError.invalidState }
        let parts = text.split(separator: "\n", omittingEmptySubsequences: false)
        guard parts.count == 4, parts[3].isEmpty, parts[1].hasPrefix("workspace:"), parts[2].hasPrefix("device:") else {
            throw GuestRepositoryError.invalidState
        }
        guard parts[0] == "guest-local-repository:2" else {
            if parts[0].hasPrefix("guest-local-repository:") { throw GuestRepositoryError.unsupportedVersion }
            throw GuestRepositoryError.invalidState
        }
        guard data == marker(identity) else { throw GuestRepositoryError.identityMismatch }
    }
    static func prepareDirectory(_ directory: URL, protection: RepositoryProtection) throws {
        try FileManager.default.setAttributes([.protectionKey: FileProtectionType.complete, .posixPermissions: 0o700], ofItemAtPath: directory.path)
        try exclude(directory)
        try verifyItem(directory, directory: true, protection: protection)
    }
    static func exclude(_ url: URL) throws {
        var target = url; var values = URLResourceValues(); values.isExcludedFromBackup = true
        try target.setResourceValues(values)
    }
    static func verifyItem(_ url: URL, directory: Bool, protection: RepositoryProtection) throws {
        var info = stat()
        guard lstat(url.path, &info) == 0 else { throw GuestRepositoryError.unavailable }
        guard directory ? (info.st_mode & S_IFMT) == S_IFDIR : ((info.st_mode & S_IFMT) == S_IFREG && info.st_nlink == 1) else {
            throw GuestRepositoryError.invalidState
        }
        var fresh = URL(fileURLWithPath: url.path, isDirectory: directory)
        fresh.removeCachedResourceValue(forKey: .isExcludedFromBackupKey)
        guard try fresh.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup == true else { throw GuestRepositoryError.unavailable }
        switch protection {
        case .platform:
            guard try FileManager.default.attributesOfItem(atPath: url.path)[.protectionKey] as? FileProtectionType == .complete else {
                throw GuestRepositoryError.unavailable
            }
        #if DEBUG
        case .synthetic(let check): try check(url)
        #endif
        }
    }
    static func createEmptyFile(_ url: URL, protection: RepositoryProtection) throws {
        let fd = Darwin.open(url.path, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0o600)
        guard fd >= 0 else { throw GuestRepositoryError.unavailable }
        defer { _ = Darwin.close(fd) }
        try exclude(url)
        try verifyItem(url, directory: false, protection: protection)
        guard fsync(fd) == 0 else { throw GuestRepositoryError.unavailable }
    }
    static func writeNewFile(_ url: URL, data: Data, protection: RepositoryProtection) throws {
        let fd = Darwin.open(url.path, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0o600)
        guard fd >= 0 else { throw GuestRepositoryError.unavailable }
        defer { _ = Darwin.close(fd) }
        try exclude(url)
        try verifyItem(url, directory: false, protection: protection)
        try data.withUnsafeBytes { bytes in
            var offset = 0
            while offset < bytes.count {
                let count = Darwin.write(fd, bytes.baseAddress!.advanced(by: offset), bytes.count - offset)
                guard count > 0 else { throw GuestRepositoryError.unavailable }
                offset += count
            }
        }
        guard fsync(fd) == 0 else { throw GuestRepositoryError.unavailable }
        try verifyItem(url, directory: false, protection: protection)
    }
    static func readBounded(_ url: URL, limit: Int) throws -> Data {
        let fd = Darwin.open(url.path, O_RDONLY | O_NOFOLLOW | O_CLOEXEC)
        guard fd >= 0 else { throw GuestRepositoryError.unavailable }
        defer { _ = Darwin.close(fd) }
        var info = stat()
        guard fstat(fd, &info) == 0, (info.st_mode & S_IFMT) == S_IFREG, info.st_nlink == 1,
              info.st_size >= 0, info.st_size <= limit else { throw GuestRepositoryError.invalidState }
        var bytes = [UInt8](repeating: 0, count: limit + 1)
        let count = Darwin.read(fd, &bytes, bytes.count)
        guard count == info.st_size else { throw GuestRepositoryError.invalidState }
        return Data(bytes.prefix(count))
    }
    static func excludeNewFiles(_ folder: URL, before: Set<String>) throws {
        let current = try names(folder)
        var failure: Error?
        for name in current.subtracting(before).intersection(allowed).sorted() {
            do {
                let file = folder.appendingPathComponent(name)
                var info = stat()
                guard lstat(file.path, &info) == 0, (info.st_mode & S_IFMT) == S_IFREG, info.st_nlink == 1 else {
                    throw GuestRepositoryError.invalidState
                }
                try exclude(file)
            } catch {
                if failure == nil { failure = error }
            }
        }
        guard current.isSubset(of: allowed) else { throw GuestRepositoryError.invalidState }
        if let failure { throw failure }
    }
    private static func preflight(folder: URL, protection: RepositoryProtection,
                                  validateRecordsFor identity: GuestWorkspaceIdentity?) throws {
        let parent = folder.deletingLastPathComponent()
        let stagingRoot = parent.appendingPathComponent("GuestRepositoryPreflightV2", isDirectory: true)
        var info = stat()
        if lstat(stagingRoot.path, &info) != 0 {
            guard errno == ENOENT else { throw GuestRepositoryError.unavailable }
            if mkdir(stagingRoot.path, 0o700) == 0 { try prepareDirectory(stagingRoot, protection: protection) }
            else if errno != EEXIST { throw GuestRepositoryError.unavailable }
        }
        try verifyItem(stagingRoot, directory: true, protection: protection)
        let scratch = stagingRoot.appendingPathComponent("snapshot-" + UUID().uuidString.lowercased(), isDirectory: true)
        let reference = stagingRoot.appendingPathComponent("reference-" + UUID().uuidString.lowercased(), isDirectory: true)
        guard mkdir(scratch.path, 0o700) == 0 else { throw GuestRepositoryError.unavailable }
        try prepareDirectory(scratch, protection: protection)
        guard mkdir(reference.path, 0o700) == 0 else { throw GuestRepositoryError.unavailable }
        try prepareDirectory(reference, protection: protection)
        let originalNames = try names(folder)
        for suffix in ["", "-wal", "-shm"] where originalNames.contains(storeName + suffix) {
            try copyProtected(folder.appendingPathComponent(storeName + suffix),
                              to: scratch.appendingPathComponent("snapshot.sqlite" + suffix), protection: protection)
        }
        let copiedBefore = try names(scratch)
        let refURL = reference.appendingPathComponent("reference.sqlite")
        let schema = Schema(versionedSchema: GuestRepositorySchemaV2.self)
        let config = ModelConfiguration("GuestLocalRepositoryV2", schema: schema, url: refURL, cloudKitDatabase: .none)
        guard config.groupAppContainerIdentifier == nil, config.cloudKitContainerIdentifier == nil else { throw GuestRepositoryError.invalidState }
        let referenceContainer = try ModelContainer(for: schema, configurations: [config])
        RepositoryLifetime.retain(referenceContainer)
        try checkScratch(reference, allowed: referenceNames, before: [], protection: protection)
        let refBefore = try names(reference)
        let copyURL = scratch.appendingPathComponent("snapshot.sqlite")
        let outcome: Result<Void, Error>
        do {
            let options: [AnyHashable: Any] = [NSReadOnlyPersistentStoreOption: true]
            let expected = try NSPersistentStoreCoordinator.metadataForPersistentStore(ofType: NSSQLiteStoreType, at: refURL, options: options)
            let actual = try NSPersistentStoreCoordinator.metadataForPersistentStore(ofType: NSSQLiteStoreType, at: copyURL, options: options)
            guard let hashes = expected[NSStoreModelVersionHashesKey] as? [String: Data], !hashes.isEmpty,
                  let actualHashes = actual[NSStoreModelVersionHashesKey] as? [String: Data], hashes == actualHashes,
                  let versions = expected[NSStoreModelVersionIdentifiersKey] as? [String], !versions.isEmpty,
                  let actualVersions = actual[NSStoreModelVersionIdentifiersKey] as? [String], versions.sorted() == actualVersions.sorted() else {
                throw GuestRepositoryError.unsupportedVersion
            }
            try integrity(copyURL)
            if let identity {
                try checkScratch(scratch, allowed: copyNames, before: copiedBefore, protection: protection)
                let context = try readOnlySnapshotContext(at: copyURL, schema: schema)
                try GuestLocalRepository.validateRecoveryCandidate(context, identity: identity)
            }
            outcome = .success(())
        } catch { outcome = .failure(error) }
        try checkScratch(reference, allowed: referenceNames, before: refBefore, protection: protection)
        try checkScratch(scratch, allowed: copyNames, before: copiedBefore, protection: protection)
        try outcome.get()
    }
    static func readOnlySnapshotContext(at url: URL, schema: Schema,
                                        invalidConfiguration: any Error = GuestRepositoryError.invalidState) throws -> ModelContext {
        let config = ModelConfiguration("GuestLocalRepositoryV2", schema: schema, url: url,
                                        allowsSave: false, cloudKitDatabase: .none)
        guard config.url.standardizedFileURL == url.standardizedFileURL,
              config.groupAppContainerIdentifier == nil, config.cloudKitContainerIdentifier == nil else {
            throw invalidConfiguration
        }
        let container = try ModelContainer(for: schema, configurations: [config])
        RepositoryLifetime.retain(container)
        let context = ModelContext(container)
        context.autosaveEnabled = false
        return context
    }
    static func copyProtected(_ source: URL, to destination: URL, protection: RepositoryProtection) throws {
        try verifyItem(source, directory: false, protection: protection)
        let input = Darwin.open(source.path, O_RDONLY | O_NOFOLLOW | O_CLOEXEC)
        guard input >= 0 else { throw GuestRepositoryError.unavailable }
        defer { _ = Darwin.close(input) }
        var info = stat()
        guard fstat(input, &info) == 0, (info.st_mode & S_IFMT) == S_IFREG, info.st_nlink == 1 else { throw GuestRepositoryError.invalidState }
        let output = Darwin.open(destination.path, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0o600)
        guard output >= 0 else { throw GuestRepositoryError.unavailable }
        defer { _ = Darwin.close(output) }
        try exclude(destination)
        try verifyItem(destination, directory: false, protection: protection)
        var buffer = [UInt8](repeating: 0, count: 65536)
        while true {
            let count = Darwin.read(input, &buffer, buffer.count)
            guard count >= 0 else { throw GuestRepositoryError.unavailable }
            if count == 0 { break }
            try buffer.withUnsafeBytes { bytes in
                var offset = 0
                while offset < count {
                    let written = Darwin.write(output, bytes.baseAddress!.advanced(by: offset), count - offset)
                    guard written > 0 else { throw GuestRepositoryError.unavailable }
                    offset += written
                }
            }
        }
        guard fsync(output) == 0 else { throw GuestRepositoryError.unavailable }
        try verifyItem(destination, directory: false, protection: protection)
    }
    static func checkScratch(_ folder: URL, allowed: Set<String>, before: Set<String>, protection: RepositoryProtection) throws {
        try verifyItem(folder, directory: true, protection: protection)
        let current = try names(folder)
        guard current.isSubset(of: allowed) else { throw GuestRepositoryError.invalidState }
        for name in current {
            let url = folder.appendingPathComponent(name)
            if !before.contains(name) { try exclude(url) }
            try verifyItem(url, directory: false, protection: protection)
        }
    }
    static func integrity(_ url: URL) throws {
        var database: OpaquePointer?
        let status = sqlite3_open_v2(url.path, &database, SQLITE_OPEN_READONLY | SQLITE_OPEN_NOMUTEX, nil)
        defer { if let database { sqlite3_close(database) } }
        guard status == SQLITE_OK, let database else { throw GuestRepositoryError.invalidState }
        var statement: OpaquePointer?
        guard sqlite3_prepare_v2(database, "PRAGMA integrity_check", -1, &statement, nil) == SQLITE_OK, let statement else {
            throw GuestRepositoryError.invalidState
        }
        defer { sqlite3_finalize(statement) }
        guard sqlite3_step(statement) == SQLITE_ROW, let text = sqlite3_column_text(statement, 0),
              String(cString: text) == "ok", sqlite3_step(statement) == SQLITE_DONE else { throw GuestRepositoryError.invalidState }
    }
}
