#if DEBUG
import CryptoKit
import CoreData
import Darwin
import DomainTypes
import Foundation
import SQLite3
import SwiftData
import Synchronization

/// A synthetic value used only in tests; it is not a health record or wire format.
public struct SyntheticMutation: Sendable {
    public let metadata: LocalCommandMetadata
    public let recordID: RecordID
    public let value: Int64

    public init(metadata: LocalCommandMetadata, recordID: RecordID, value: Int64) {
        self.metadata = metadata
        self.recordID = recordID
        self.value = value
    }
}

public enum SyntheticCommitResult: Equatable, Sendable { case applied, replayed }
public enum SyntheticTransactionError: Error, Equatable, Sendable {
    case busy
    case unavailable
    case invalidFixture
    case conflictingCommand
    case injectedFailure
    /// A save was attempted: it may have committed even if the caller saw an error.
    case indeterminate
}
public enum SyntheticFailurePoint: Sendable {
    case afterRecord, afterReceipt, afterOutbox, beforeSave, simulatedSaveFailure, afterSave
}
public struct SyntheticTransactionSnapshot: Equatable, Sendable {
    public let value: Int64?
    public let receiptCount: Int
    public let outboxCount: Int
}

private enum SyntheticAtomicSchemaV1: VersionedSchema {
    static let versionIdentifier = Schema.Version(1, 0, 0)
    static var models: [any PersistentModel.Type] { [Record.self, Receipt.self, Outbox.self] }

    @Model final class Record {
        @Attribute(.unique) var key: String
        var workspaceID: String
        var recordID: String
        var value: Int64
        init(key: String, workspaceID: String, recordID: String, value: Int64) {
            self.key = key
            self.workspaceID = workspaceID
            self.recordID = recordID
            self.value = value
        }
    }
    @Model final class Receipt {
        @Attribute(.unique) var commandID: String
        var workspaceID: String
        var fingerprint: Data
        init(commandID: String, workspaceID: String, fingerprint: Data) {
            self.commandID = commandID
            self.workspaceID = workspaceID
            self.fingerprint = fingerprint
        }
    }
    @Model final class Outbox {
        @Attribute(.unique) var commandID: String
        var workspaceID: String
        var scope: String
        init(commandID: String, workspaceID: String, scope: String) {
            self.commandID = commandID
            self.workspaceID = workspaceID
            self.scope = scope
        }
    }
}

private enum AtomicFixtureLifetime {
    private static let locks = Mutex<[Int32]>([])
    private static let containers = Mutex<[ModelContainer]>([])
    static func retain(_ descriptor: Int32) { locks.withLock { $0.append(descriptor) } }
    static func retain(_ container: ModelContainer) { containers.withLock { $0.append(container) } }
}

/// Test-only synthetic transaction harness. No account, consent, transport,
/// authorization, protected health storage or server behavior is implemented.
/// Use one actor per store. The store lock is held until process termination.
public actor SyntheticAtomicCommandStore {
    private let container: ModelContainer

    /// Only isolated synthetic paths under the process temporary directory are accepted.
    public init(syntheticDirectory: URL, allowsSave: Bool = true) throws {
        var lock: Int32 = -1
        var retained = false
        defer { if lock >= 0 && !retained { Darwin.close(lock) } }
        do {
            let root = URL(fileURLWithPath: NSTemporaryDirectory(), isDirectory: true).resolvingSymlinksInPath()
            let folder = syntheticDirectory.standardizedFileURL.resolvingSymlinksInPath()
            guard folder.pathComponents.count > root.pathComponents.count,
                  Array(folder.pathComponents.prefix(root.pathComponents.count)) == root.pathComponents else {
                throw SyntheticTransactionError.invalidFixture
            }
            var info = stat()
            if lstat(folder.path, &info) != 0 {
                guard errno == ENOENT else { throw SyntheticTransactionError.unavailable }
                try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: false,
                                                        attributes: [.posixPermissions: 0o700])
            }
            guard lstat(folder.path, &info) == 0, (info.st_mode & S_IFMT) == S_IFDIR else {
                throw SyntheticTransactionError.invalidFixture
            }
            let lockURL = folder.appendingPathComponent(".synthetic-atomic.lock")
            lock = Darwin.open(lockURL.path, O_RDWR | O_CREAT | O_NOFOLLOW | O_CLOEXEC, 0o600)
            guard lock >= 0 else { throw SyntheticTransactionError.unavailable }
            var lockInfo = stat()
            guard fstat(lock, &lockInfo) == 0, (lockInfo.st_mode & S_IFMT) == S_IFREG,
                  lockInfo.st_nlink == 1 else { throw SyntheticTransactionError.invalidFixture }
            guard flock(lock, LOCK_EX | LOCK_NB) == 0 else { throw SyntheticTransactionError.busy }
            let names = Set(try FileManager.default.contentsOfDirectory(atPath: folder.path))
            let allowed: Set<String> = [".synthetic-atomic.lock", "fixture.version", "AtomicFixture.sqlite",
                                        "AtomicFixture.sqlite-wal", "AtomicFixture.sqlite-shm"]
            guard names.isSubset(of: allowed) else { throw SyntheticTransactionError.invalidFixture }
            let markerURL = folder.appendingPathComponent("fixture.version")
            let storeURL = folder.appendingPathComponent("AtomicFixture.sqlite")
            let hasMarker = names.contains("fixture.version")
            let hasStore = names.contains("AtomicFixture.sqlite")
            guard hasMarker == hasStore else { throw SyntheticTransactionError.invalidFixture }
            let marker = Data("synthetic-atomic:1.0.0\n".utf8)
            if hasMarker {
                for name in names {
                    var item = stat()
                    guard lstat(folder.appendingPathComponent(name).path, &item) == 0,
                          (item.st_mode & S_IFMT) == S_IFREG, item.st_nlink == 1 else {
                        throw SyntheticTransactionError.invalidFixture
                    }
                }
                let handle = try FileHandle(forReadingFrom: markerURL)
                let found = try handle.read(upToCount: marker.count + 1) ?? Data()
                try handle.close()
                guard found == marker else { throw SyntheticTransactionError.invalidFixture }
                // A matching marker is not proof of the store's physical model.
                // SwiftData can auto-migrate incompatible models on open, so
                // compare metadata and integrity on a detached synthetic copy.
                try Self.preflightExistingStore(folder)
            } else {
                guard names == [".synthetic-atomic.lock"] else { throw SyntheticTransactionError.invalidFixture }
                try marker.write(to: markerURL, options: .withoutOverwriting)
            }
            let schema = Schema(versionedSchema: SyntheticAtomicSchemaV1.self)
            let configuration = ModelConfiguration("SyntheticAtomicFixture", schema: schema, url: storeURL,
                                                   allowsSave: allowsSave, cloudKitDatabase: .none)
            guard configuration.url.standardizedFileURL == storeURL.standardizedFileURL,
                  configuration.groupAppContainerIdentifier == nil,
                  configuration.cloudKitContainerIdentifier == nil else {
                throw SyntheticTransactionError.invalidFixture
            }
            // SwiftData teardown is not synchronously observable; retain the lock
            // before attempting open, even if the framework later returns an error.
            AtomicFixtureLifetime.retain(lock)
            retained = true
            let opened = try ModelContainer(for: schema, configurations: [configuration])
            AtomicFixtureLifetime.retain(opened)
            container = opened
        } catch let error as SyntheticTransactionError {
            throw error
        } catch {
            throw SyntheticTransactionError.unavailable
        }
    }

    /// All mutations and receipt/outbox inserts are staged on one context and
    /// committed by one save. Scope eligibility here is synthetic classification
    /// only; it does not imply permission to transmit anything.
    public func commit(_ command: SyntheticMutation, injecting failure: SyntheticFailurePoint? = nil) throws -> SyntheticCommitResult {
        let context = ModelContext(container)
        context.autosaveEnabled = false
        var saveAttempted = false
        do {
            let commandID = command.metadata.commandID.rawValue.uuidString.lowercased()
            let workspaceID = command.metadata.workspaceID.rawValue.uuidString.lowercased()
            let recordID = command.recordID.rawValue.uuidString.lowercased()
            let fingerprint = try Self.fingerprint(command)
            let receipts = try context.fetch(FetchDescriptor<SyntheticAtomicSchemaV1.Receipt>())
            if let existing = receipts.first(where: { $0.commandID == commandID }) {
                guard existing.fingerprint == fingerprint else { throw SyntheticTransactionError.conflictingCommand }
                return .replayed
            }
            let recordKey = workspaceID + ":" + recordID
            let records = try context.fetch(FetchDescriptor<SyntheticAtomicSchemaV1.Record>())
            if let existing = records.first(where: { $0.key == recordKey }) {
                existing.value = command.value
            } else {
                context.insert(SyntheticAtomicSchemaV1.Record(key: recordKey, workspaceID: workspaceID,
                                                               recordID: recordID, value: command.value))
            }
            if failure == .afterRecord { throw SyntheticTransactionError.injectedFailure }
            context.insert(SyntheticAtomicSchemaV1.Receipt(commandID: commandID, workspaceID: workspaceID,
                                                            fingerprint: fingerprint))
            if failure == .afterReceipt { throw SyntheticTransactionError.injectedFailure }
            if command.metadata.deliveryScope.cloudDelivery == .requiresAdditionalChecks {
                context.insert(SyntheticAtomicSchemaV1.Outbox(commandID: commandID, workspaceID: workspaceID,
                                                               scope: command.metadata.deliveryScope.rawValue))
            }
            if failure == .afterOutbox || failure == .beforeSave { throw SyntheticTransactionError.injectedFailure }
            saveAttempted = true
            if failure == .simulatedSaveFailure { throw SyntheticTransactionError.injectedFailure }
            try context.save()
            if failure == .afterSave { throw SyntheticTransactionError.injectedFailure }
            return .applied
        } catch {
            context.rollback()
            if saveAttempted { throw SyntheticTransactionError.indeterminate }
            if let known = error as? SyntheticTransactionError { throw known }
            throw SyntheticTransactionError.unavailable
        }
    }

    public func snapshot(workspaceID: WorkspaceID, recordID: RecordID) throws -> SyntheticTransactionSnapshot {
        do {
            let context = ModelContext(container)
            context.autosaveEnabled = false
            let workspace = workspaceID.rawValue.uuidString.lowercased()
            let record = recordID.rawValue.uuidString.lowercased()
            let records = try context.fetch(FetchDescriptor<SyntheticAtomicSchemaV1.Record>())
            let receipts = try context.fetch(FetchDescriptor<SyntheticAtomicSchemaV1.Receipt>())
            let outbox = try context.fetch(FetchDescriptor<SyntheticAtomicSchemaV1.Outbox>())
            return SyntheticTransactionSnapshot(value: records.first { $0.workspaceID == workspace && $0.recordID == record }?.value,
                                                receiptCount: receipts.filter { $0.workspaceID == workspace }.count,
                                                outboxCount: outbox.filter { $0.workspaceID == workspace }.count)
        } catch { throw SyntheticTransactionError.unavailable }
    }

    private struct FingerprintFields: Encodable {
        let format: String
        let workspaceID: String
        let commandID: String
        let deviceID: String
        let occurredAtMilliseconds: Int64
        let scope: String
        let recordID: String
        let value: Int64
    }

    private static func preflightExistingStore(_ folder: URL) throws {
        let manager = FileManager.default
        let parent = folder.deletingLastPathComponent()
        let scratch = try syntheticScratch(parent: parent, prefix: ".atomic-snapshot-")
        let reference = try syntheticScratch(parent: parent, prefix: ".atomic-reference-")
        let copyURL = scratch.appendingPathComponent("snapshot.sqlite")
        let referenceURL = reference.appendingPathComponent("reference.sqlite")
        let sourceNames = Set(try manager.contentsOfDirectory(atPath: folder.path))
        for suffix in ["", "-wal", "-shm"] where sourceNames.contains("AtomicFixture.sqlite" + suffix) {
            let source = folder.appendingPathComponent("AtomicFixture.sqlite" + suffix)
            let copy = scratch.appendingPathComponent("snapshot.sqlite" + suffix)
            try manager.copyItem(at: source, to: copy)
            try markExcluded(copy)
        }
        let schema = Schema(versionedSchema: SyntheticAtomicSchemaV1.self)
        let config = ModelConfiguration("SyntheticAtomicFixture", schema: schema, url: referenceURL,
                                        allowsSave: true, cloudKitDatabase: .none)
        guard config.groupAppContainerIdentifier == nil, config.cloudKitContainerIdentifier == nil else {
            throw SyntheticTransactionError.invalidFixture
        }
        let container = try ModelContainer(for: schema, configurations: [config])
        AtomicFixtureLifetime.retain(container)
        try verifyScratch(reference, allowed: ["reference.sqlite", "reference.sqlite-wal", "reference.sqlite-shm"])
        let options: [AnyHashable: Any] = [NSReadOnlyPersistentStoreOption: true]
        let expected = try NSPersistentStoreCoordinator.metadataForPersistentStore(ofType: NSSQLiteStoreType,
                                                                                     at: referenceURL, options: options)
        let actual = try NSPersistentStoreCoordinator.metadataForPersistentStore(ofType: NSSQLiteStoreType,
                                                                                   at: copyURL, options: options)
        guard let expectedHashes = expected[NSStoreModelVersionHashesKey] as? [String: Data], !expectedHashes.isEmpty,
              let actualHashes = actual[NSStoreModelVersionHashesKey] as? [String: Data], actualHashes == expectedHashes,
              let expectedVersions = expected[NSStoreModelVersionIdentifiersKey] as? [String], !expectedVersions.isEmpty,
              let actualVersions = actual[NSStoreModelVersionIdentifiersKey] as? [String],
              actualVersions.sorted() == expectedVersions.sorted() else { throw SyntheticTransactionError.invalidFixture }
        try checkIntegrity(copyURL)
        try verifyScratch(reference, allowed: ["reference.sqlite", "reference.sqlite-wal", "reference.sqlite-shm"])
        try verifyScratch(scratch, allowed: ["snapshot.sqlite", "snapshot.sqlite-wal", "snapshot.sqlite-shm"])
        // Core Data does not promise synchronous teardown; never unlink these
        // synthetic-only snapshots or reference files while the process runs.
    }

    private static func syntheticScratch(parent: URL, prefix: String) throws -> URL {
        let directory = parent.appendingPathComponent(prefix + UUID().uuidString, isDirectory: true)
        guard Darwin.mkdir(directory.path, 0o700) == 0 else { throw SyntheticTransactionError.unavailable }
        try FileManager.default.setAttributes([.protectionKey: FileProtectionType.complete,
                                               .posixPermissions: 0o700], ofItemAtPath: directory.path)
        try markExcluded(directory)
        return directory
    }

    private static func markExcluded(_ url: URL) throws {
        var target = url
        var values = URLResourceValues()
        values.isExcludedFromBackup = true
        try target.setResourceValues(values)
    }

    private static func verifyScratch(_ directory: URL, allowed: Set<String>) throws {
        var directoryInfo = stat()
        guard lstat(directory.path, &directoryInfo) == 0, (directoryInfo.st_mode & S_IFMT) == S_IFDIR else {
            throw SyntheticTransactionError.invalidFixture
        }
        var freshDirectory = URL(fileURLWithPath: directory.path, isDirectory: true)
        freshDirectory.removeCachedResourceValue(forKey: .isExcludedFromBackupKey)
        guard try freshDirectory.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup == true else {
            throw SyntheticTransactionError.unavailable
        }
        let names = Set(try FileManager.default.contentsOfDirectory(atPath: directory.path))
        guard names.isSubset(of: allowed) else { throw SyntheticTransactionError.invalidFixture }
        for name in names {
            let file = directory.appendingPathComponent(name)
            var info = stat()
            guard lstat(file.path, &info) == 0, (info.st_mode & S_IFMT) == S_IFREG, info.st_nlink == 1 else {
                throw SyntheticTransactionError.invalidFixture
            }
            try markExcluded(file)
            var fresh = URL(fileURLWithPath: file.path)
            fresh.removeCachedResourceValue(forKey: .isExcludedFromBackupKey)
            guard try fresh.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup == true else {
                throw SyntheticTransactionError.unavailable
            }
        }
    }

    private static func checkIntegrity(_ url: URL) throws {
        var database: OpaquePointer?
        let status = sqlite3_open_v2(url.path, &database, SQLITE_OPEN_READONLY | SQLITE_OPEN_NOMUTEX, nil)
        defer { if let database { sqlite3_close(database) } }
        guard status == SQLITE_OK, let database else { throw SyntheticTransactionError.invalidFixture }
        var statement: OpaquePointer?
        guard sqlite3_prepare_v2(database, "PRAGMA integrity_check", -1, &statement, nil) == SQLITE_OK,
              let statement else { throw SyntheticTransactionError.invalidFixture }
        defer { sqlite3_finalize(statement) }
        guard sqlite3_step(statement) == SQLITE_ROW, let text = sqlite3_column_text(statement, 0),
              String(cString: text) == "ok", sqlite3_step(statement) == SQLITE_DONE else {
            throw SyntheticTransactionError.invalidFixture
        }
    }

    private static func fingerprint(_ command: SyntheticMutation) throws -> Data {
        let fields = FingerprintFields(format: "synthetic-command-v1",
                                       workspaceID: command.metadata.workspaceID.rawValue.uuidString.lowercased(),
                                       commandID: command.metadata.commandID.rawValue.uuidString.lowercased(),
                                       deviceID: command.metadata.deviceID.rawValue.uuidString.lowercased(),
                                       occurredAtMilliseconds: command.metadata.occurredAt.millisecondsSince1970,
                                       scope: command.metadata.deliveryScope.rawValue,
                                       recordID: command.recordID.rawValue.uuidString.lowercased(), value: command.value)
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys, .withoutEscapingSlashes]
        return Data(SHA256.hash(data: try encoder.encode(fields)))
    }
}
#endif
