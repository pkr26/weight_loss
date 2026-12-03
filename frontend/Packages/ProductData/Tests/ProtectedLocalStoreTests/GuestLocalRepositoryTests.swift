#if DEBUG
import DomainTypes
import Foundation
import SQLite3
import SwiftData
import Synchronization
import XCTest
@testable import ProtectedLocalStore

private enum AlienGuestSchema: VersionedSchema {
    static let versionIdentifier = Schema.Version(1, 0, 0)
    static var models: [any PersistentModel.Type] { [Alien.self] }
    @Model final class Alien { var value: String; init(value: String) { self.value = value } }
}

@MainActor
final class GuestLocalRepositoryTests: XCTestCase {
    private struct VerificationProbe: Sendable { var count = 0; var failAt: Int? }
    private func location() throws -> URL {
        let base = ProcessInfo.processInfo.environment["WL_P2_TEST_ROOT"].map { URL(fileURLWithPath: $0, isDirectory: true) }
            ?? FileManager.default.temporaryDirectory
        let parent = base.appendingPathComponent("guest-repo-test-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: false)
        return parent.appendingPathComponent("store", isDirectory: true)
    }
    private func identity() -> GuestWorkspaceIdentity {
        GuestWorkspaceIdentity(workspaceID: WorkspaceID(rawValue: UUID())!, deviceID: DeviceID(rawValue: UUID())!)
    }
    private func repository(_ path: URL, _ identity: GuestWorkspaceIdentity, mode: GuestRepositoryOpenMode = .createFresh,
                            allowsSave: Bool = true) throws -> GuestLocalRepository {
        try GuestLocalRepository(syntheticDirectory: path, identity: identity, mode: mode, allowsSave: allowsSave, protectionCheck: { _ in })
    }
    private func mutation(_ identity: GuestWorkspaceIdentity, record: RecordID, command: CommandID = CommandID(rawValue: UUID())!,
                          scope: LocalDeliveryScope = .localOnly, payload: Data = Data("synthetic".utf8), time: Int64 = 1_700_000_000_000) -> GuestLocalMutation {
        GuestLocalMutation(metadata: LocalCommandMetadata(workspaceID: identity.workspaceID, commandID: command, deviceID: identity.deviceID,
                                                          occurredAt: Instant(millisecondsSince1970: time)!, deliveryScope: scope),
                           recordID: record, payload: payload)
    }
    private func detachedCopy(from source: URL, markerSource: URL) throws -> URL {
        let destination = try location()
        try FileManager.default.createDirectory(at: destination, withIntermediateDirectories: false)
        var directory = destination
        var values = URLResourceValues(); values.isExcludedFromBackup = true
        try directory.setResourceValues(values)
        for name in [".guest-repository.lock", "repository.version"] {
            try FileManager.default.copyItem(at: markerSource.appendingPathComponent(name), to: destination.appendingPathComponent(name))
            var file = destination.appendingPathComponent(name)
            try file.setResourceValues(values)
        }
        var input: OpaquePointer?; var output: OpaquePointer?
        guard sqlite3_open_v2(source.path, &input, SQLITE_OPEN_READONLY, nil) == SQLITE_OK,
              sqlite3_open_v2(destination.appendingPathComponent("GuestRepository.sqlite").path, &output,
                              SQLITE_OPEN_READWRITE | SQLITE_OPEN_CREATE, nil) == SQLITE_OK,
              let input, let output else { throw GuestRepositoryError.unavailable }
        defer { sqlite3_close(input); sqlite3_close(output) }
        guard let backup = sqlite3_backup_init(output, "main", input, "main") else { throw GuestRepositoryError.unavailable }
        let status = sqlite3_backup_step(backup, -1)
        guard sqlite3_backup_finish(backup) == SQLITE_OK, status == SQLITE_DONE else { throw GuestRepositoryError.unavailable }
        var database = destination.appendingPathComponent("GuestRepository.sqlite")
        try database.setResourceValues(values)
        return destination
    }
    private func tamper(_ directory: URL, sql: String) throws {
        let url = directory.appendingPathComponent("GuestRepository.sqlite")
        var database: OpaquePointer?
        guard sqlite3_open_v2(url.path, &database, SQLITE_OPEN_READWRITE, nil) == SQLITE_OK, let database else {
            throw GuestRepositoryError.unavailable
        }
        let status = sqlite3_exec(database, sql, nil, nil, nil)
        guard sqlite3_close(database) == SQLITE_OK, status == SQLITE_OK else { throw GuestRepositoryError.unavailable }
        var values = URLResourceValues(); values.isExcludedFromBackup = true
        for name in ["GuestRepository.sqlite", "GuestRepository.sqlite-wal", "GuestRepository.sqlite-shm"] {
            var file = directory.appendingPathComponent(name)
            if FileManager.default.fileExists(atPath: file.path) { try file.setResourceValues(values) }
        }
    }
    func testWorkspaceRevisionAndOriginalReplayAfterLaterChanges() async throws {
        let owner = identity(); let repo = try repository(location(), owner)
        let a = RecordID(rawValue: UUID())!; let b = RecordID(rawValue: UUID())!
        let first = mutation(owner, record: a, payload: Data("one".utf8))
        let result1 = try await repo.apply(first)
        let result2 = try await repo.apply(mutation(owner, record: b, payload: Data("two".utf8)))
        let result3 = try await repo.apply(mutation(owner, record: a, payload: Data("three".utf8)))
        XCTAssertEqual([result1.revision, result2.revision, result3.revision], [1, 2, 3])
        XCTAssertEqual(result1.status, .applied)
        let replay = try await repo.apply(first)
        XCTAssertEqual(replay.status, .alreadyApplied)
        XCTAssertEqual(replay.revision, result1.revision)
        XCTAssertEqual(replay.recordID, a)
        XCTAssertEqual(replay.commandID, first.metadata.commandID)
        let current = try await repo.read(a)
        XCTAssertEqual(current?.revision, result3.revision)
        XCTAssertEqual(current?.payload, Data("three".utf8))
        let result4 = try await repo.apply(mutation(owner, record: b))
        XCTAssertEqual(result4.revision, 4)
    }
    func testConflictsWorkspaceDeviceScopeAndBoundedPayloadFailWithoutAdvancingClock() async throws {
        let owner = identity(); let repo = try repository(location(), owner)
        let record = RecordID(rawValue: UUID())!; let id = CommandID(rawValue: UUID())!
        _ = try await repo.apply(mutation(owner, record: record, command: id))
        do { _ = try await repo.apply(mutation(owner, record: record, command: id, payload: Data("different".utf8))); XCTFail() }
        catch { XCTAssertEqual(error as? GuestRepositoryError, .conflictingCommand) }
        do { _ = try await repo.apply(mutation(owner, record: record, scope: .appSync)); XCTFail() }
        catch { XCTAssertEqual(error as? GuestRepositoryError, .unsupportedScope) }
        do { _ = try await repo.apply(mutation(identity(), record: record)); XCTFail() }
        catch { XCTAssertEqual(error as? GuestRepositoryError, .identityMismatch) }
        let otherDevice = GuestWorkspaceIdentity(workspaceID: owner.workspaceID, deviceID: DeviceID(rawValue: UUID())!)
        do { _ = try await repo.apply(mutation(otherDevice, record: record)); XCTFail() }
        catch { XCTAssertEqual(error as? GuestRepositoryError, .identityMismatch) }
        do { _ = try await repo.apply(mutation(owner, record: record, payload: Data(repeating: 0, count: 4097))); XCTFail() }
        catch { XCTAssertEqual(error as? GuestRepositoryError, .invalidPayload) }
        let next = try await repo.apply(mutation(owner, record: record))
        XCTAssertEqual(next.revision, 2)
    }
    func testPreSaveFailureRollsBackRecordReceiptAndClock() async throws {
        let owner = identity(); let repo = try repository(location(), owner)
        let record = RecordID(rawValue: UUID())!
        _ = try await repo.apply(mutation(owner, record: record))
        let first = try await repo.read(record)
        for point in [GuestRepositoryFailure.afterRecord, .afterReceipt, .beforeSave] {
            do { _ = try await repo.apply(mutation(owner, record: record, payload: Data("changed".utf8)), injecting: point); XCTFail() }
            catch { XCTAssertEqual(error as? GuestRepositoryError, .unavailable) }
            let current = try await repo.read(record)
            XCTAssertEqual(current, first)
        }
        let next = try await repo.apply(mutation(owner, record: record))
        XCTAssertEqual(next.revision, 2)
    }
    func testPostSaveErrorIsIndeterminateAndInvalidatesActor() async throws {
        let owner = identity(); let repo = try repository(location(), owner)
        let record = RecordID(rawValue: UUID())!
        do { _ = try await repo.apply(mutation(owner, record: record), injecting: .afterSave); XCTFail() }
        catch { XCTAssertEqual(error as? GuestRepositoryError, .indeterminate) }
        do { _ = try await repo.read(record); XCTFail() }
        catch { XCTAssertEqual(error as? GuestRepositoryError, .unavailable) }
    }
    func testPostSaveAndReadFailuresRecheckProtectionWithoutMaskingOutcome() async throws {
        let owner = identity(); let path = try location()
        let probe = Mutex(VerificationProbe())
        let repo = try GuestLocalRepository(syntheticDirectory: path, identity: owner, mode: .createFresh, protectionCheck: { url in
            guard url.lastPathComponent == "GuestRepository.sqlite" else { return }
            try probe.withLock { state in
                state.count += 1
                if let failAt = state.failAt, state.count >= failAt { throw GuestRepositoryError.unavailable }
            }
        })
        let start = probe.withLock { state in state.failAt = state.count + 2; return state.count }
        do { _ = try await repo.apply(mutation(owner, record: RecordID(rawValue: UUID())!), injecting: .afterSave); XCTFail() }
        catch { XCTAssertEqual(error as? GuestRepositoryError, .indeterminate) }
        XCTAssertGreaterThanOrEqual(probe.withLock { $0.count }, start + 2)
        do { _ = try await repo.read(RecordID(rawValue: UUID())!); XCTFail() }
        catch { XCTAssertEqual(error as? GuestRepositoryError, .unavailable) }

        let secondOwner = identity(); let secondPath = try location(); let secondProbe = Mutex(VerificationProbe())
        let second = try GuestLocalRepository(syntheticDirectory: secondPath, identity: secondOwner, mode: .createFresh, protectionCheck: { url in
            guard url.lastPathComponent == "GuestRepository.sqlite" else { return }
            try secondProbe.withLock { state in
                state.count += 1
                if let failAt = state.failAt, state.count >= failAt { throw GuestRepositoryError.unavailable }
            }
        })
        let secondStart = secondProbe.withLock { state in state.failAt = state.count + 2; return state.count }
        do { _ = try await second.read(RecordID(rawValue: UUID())!); XCTFail() }
        catch { XCTAssertEqual(error as? GuestRepositoryError, .unavailable) }
        XCTAssertGreaterThanOrEqual(secondProbe.withLock { $0.count }, secondStart + 3)
    }
    func testConcurrentReplayAndCommandsAreSerialized() async throws {
        let owner = identity(); let repo = try repository(location(), owner)
        let record = RecordID(rawValue: UUID())!; let command = mutation(owner, record: record)
        let results = try await withThrowingTaskGroup(of: GuestLocalMutationResult.self) { group in
            for _ in 0..<12 { group.addTask { try await repo.apply(command) } }
            var all: [GuestLocalMutationResult] = []
            for try await result in group { all.append(result) }
            return all
        }
        XCTAssertEqual(results.filter { $0.status == .applied }.count, 1)
        XCTAssertTrue(results.allSatisfy { $0.revision == 1 })
        let next = try await repo.apply(mutation(owner, record: record))
        XCTAssertEqual(next.revision, 2)
    }
    func testSecondActorRejectedAndMissingStoreNotCreated() throws {
        let owner = identity(); let path = try location()
        XCTAssertThrowsError(try repository(path, owner, mode: .openExisting))
        XCTAssertFalse(FileManager.default.fileExists(atPath: path.path))
        let first = try repository(path, owner)
        XCTAssertThrowsError(try repository(path, owner, mode: .openExisting)) { XCTAssertEqual($0 as? GuestRepositoryError, .busy) }
        withExtendedLifetime(first) {}
    }

    func testIdentityMismatchAndAlienSchemaPreserveOriginalBytes() async throws {
        let owner = identity(); let source = try location(); let repo = try repository(source, owner)
        _ = try await repo.apply(mutation(owner, record: RecordID(rawValue: UUID())!))
        let copy = try detachedCopy(from: source.appendingPathComponent("GuestRepository.sqlite"), markerSource: source)
        let original = try Data(contentsOf: copy.appendingPathComponent("GuestRepository.sqlite"))
        XCTAssertThrowsError(try repository(copy, identity(), mode: .openExisting)) { XCTAssertEqual($0 as? GuestRepositoryError, .identityMismatch) }
        let differentDevice = GuestWorkspaceIdentity(workspaceID: owner.workspaceID, deviceID: DeviceID(rawValue: UUID())!)
        XCTAssertThrowsError(try repository(copy, differentDevice, mode: .openExisting)) { XCTAssertEqual($0 as? GuestRepositoryError, .identityMismatch) }
        XCTAssertEqual(try Data(contentsOf: copy.appendingPathComponent("GuestRepository.sqlite")), original)

        let alienRoot = try location()
        try FileManager.default.createDirectory(at: alienRoot, withIntermediateDirectories: false)
        let schema = Schema(versionedSchema: AlienGuestSchema.self)
        let url = alienRoot.appendingPathComponent("alien.sqlite")
        let config = ModelConfiguration("AlienGuest", schema: schema, url: url, cloudKitDatabase: .none)
        let alien = try ModelContainer(for: schema, configurations: [config])
        let context = ModelContext(alien); context.insert(AlienGuestSchema.Alien(value: "synthetic")); try context.save()
        let alienCopy = try detachedCopy(from: url, markerSource: source)
        let before = try Data(contentsOf: alienCopy.appendingPathComponent("GuestRepository.sqlite"))
        XCTAssertThrowsError(try repository(alienCopy, owner, mode: .openExisting)) { XCTAssertEqual($0 as? GuestRepositoryError, .unsupportedVersion) }
        XCTAssertEqual(try Data(contentsOf: alienCopy.appendingPathComponent("GuestRepository.sqlite")), before)
        withExtendedLifetime((alien, context, repo)) {}
    }

    func testActualReadOnlySaveFailureReturnsIndeterminate() async throws {
        let owner = identity(); let source = try location(); let repo = try repository(source, owner)
        _ = try await repo.apply(mutation(owner, record: RecordID(rawValue: UUID())!))
        let copy = try detachedCopy(from: source.appendingPathComponent("GuestRepository.sqlite"), markerSource: source)
        var sqlite: OpaquePointer?
        guard sqlite3_open_v2(copy.appendingPathComponent("GuestRepository.sqlite").path, &sqlite, SQLITE_OPEN_READWRITE, nil) == SQLITE_OK,
              let sqlite else { throw GuestRepositoryError.unavailable }
        defer { sqlite3_close(sqlite) }
        guard sqlite3_exec(sqlite, "PRAGMA journal_mode=WAL; BEGIN IMMEDIATE; COMMIT;", nil, nil, nil) == SQLITE_OK else {
            throw GuestRepositoryError.unavailable
        }
        for suffix in ["-wal", "-shm"] {
            var url = copy.appendingPathComponent("GuestRepository.sqlite" + suffix)
            if FileManager.default.fileExists(atPath: url.path) {
                var values = URLResourceValues(); values.isExcludedFromBackup = true
                try url.setResourceValues(values)
            }
        }
        let readOnly = try repository(copy, owner, mode: .openExisting, allowsSave: false)
        do { _ = try await readOnly.apply(mutation(owner, record: RecordID(rawValue: UUID())!)); XCTFail() }
        catch { XCTAssertEqual(error as? GuestRepositoryError, .indeterminate) }
        withExtendedLifetime(repo) {}
    }

    func testCorruptPageIsRejectedBeforeOpeningOriginal() async throws {
        let owner = identity(); let source = try location(); let repo = try repository(source, owner)
        _ = try await repo.apply(mutation(owner, record: RecordID(rawValue: UUID())!))
        let copy = try detachedCopy(from: source.appendingPathComponent("GuestRepository.sqlite"), markerSource: source)
        let file = copy.appendingPathComponent("GuestRepository.sqlite")
        var bytes = try Data(contentsOf: file)
        XCTAssertGreaterThan(bytes.count, 4096)
        let pageSize = Int(bytes[16]) * 256 + Int(bytes[17])
        XCTAssertGreaterThanOrEqual(pageSize, 512)
        XCTAssertLessThan(pageSize, bytes.count)
        bytes[pageSize] = 0xff
        let handle = try FileHandle(forWritingTo: file); try handle.seek(toOffset: UInt64(pageSize))
        try handle.write(contentsOf: Data([0xff])); try handle.close()
        XCTAssertThrowsError(try repository(copy, owner, mode: .openExisting))
        XCTAssertEqual(try Data(contentsOf: file), bytes)
        withExtendedLifetime(repo) {}
    }

    func testPreflightVerifiesDestinationBeforeCopyingAnyBytes() async throws {
        let owner = identity(); let source = try location(); let repo = try repository(source, owner)
        _ = try await repo.apply(mutation(owner, record: RecordID(rawValue: UUID())!))
        let copy = try detachedCopy(from: source.appendingPathComponent("GuestRepository.sqlite"), markerSource: source)
        let original = try Data(contentsOf: copy.appendingPathComponent("GuestRepository.sqlite"))
        XCTAssertThrowsError(try GuestLocalRepository(syntheticDirectory: copy, identity: owner, mode: .openExisting,
                                                      protectionCheck: { url in
            if url.lastPathComponent == "snapshot.sqlite" { throw GuestRepositoryError.unavailable }
        }))
        XCTAssertEqual(try Data(contentsOf: copy.appendingPathComponent("GuestRepository.sqlite")), original)
        let staging = copy.deletingLastPathComponent().appendingPathComponent("GuestRepositoryPreflightV2")
        let names = try FileManager.default.contentsOfDirectory(atPath: staging.path)
        let snapshot = try XCTUnwrap(names.first { $0.hasPrefix("snapshot-") })
        XCTAssertEqual(try Data(contentsOf: staging.appendingPathComponent(snapshot).appendingPathComponent("snapshot.sqlite")), Data())
        withExtendedLifetime(repo) {}
    }
    func testSemanticTamperingFailsBeforeReadOrReplay() async throws {
        let owner = identity(); let source = try location(); let repo = try repository(source, owner)
        let record = RecordID(rawValue: UUID())!; let first = mutation(owner, record: record)
        _ = try await repo.apply(first)
        _ = try await repo.apply(mutation(owner, record: record, payload: Data("later".utf8)))
        let sqlCases = ["UPDATE ZREVISIONCLOCK SET ZVALUE = 1", "DELETE FROM ZREVISIONCLOCK",
                        "UPDATE ZRECORD SET ZREVISION = 1", "DELETE FROM ZRECEIPT WHERE ZRESULTREVISION = 1",
                        "UPDATE ZRECORD SET ZPAYLOAD = X'637272'", "UPDATE ZRECORD SET ZUPDATEDAT = ZUPDATEDAT + 1"]
        for sql in sqlCases {
            for replay in [false, true] {
                let copy = try detachedCopy(from: source.appendingPathComponent("GuestRepository.sqlite"), markerSource: source)
                try tamper(copy, sql: sql)
                let opened = try repository(copy, owner, mode: .openExisting)
                do {
                    if replay { _ = try await opened.apply(first) } else { _ = try await opened.read(record) }
                    XCTFail("An inconsistent clock or latest record must fail closed.")
                } catch { XCTAssertEqual(error as? GuestRepositoryError, .invalidState) }
            }
        }
        withExtendedLifetime(repo) {}
    }
    func testControlledOwnerReopenRejectsInconsistentRecordsBeforeOpeningLiveStore() async throws {
        let owner = identity()
        let source = try location()
        let repo = try repository(source, owner)
        let record = try XCTUnwrap(RecordID(rawValue: UUID()))
        let original = mutation(owner, record: record)
        _ = try await repo.apply(original)
        let latestPayload = Data("later synthetic value".utf8)
        _ = try await repo.apply(mutation(owner, record: record, payload: latestPayload))
        let database = source.appendingPathComponent("GuestRepository.sqlite")

        let sound = try detachedCopy(from: database, markerSource: source)
        let opened = try GuestLocalRepository(controlledDirectory: sound, identity: owner,
                                              mode: .openExisting, protection: .synthetic({ _ in }))
        let latest = try await opened.read(record)
        let replay = try await opened.apply(original)
        XCTAssertEqual(latest?.payload, latestPayload)
        XCTAssertEqual(replay.status, .alreadyApplied)
        XCTAssertEqual(replay.revision, 1)

        for sql in ["UPDATE ZREVISIONCLOCK SET ZVALUE = 1", "UPDATE ZRECORD SET ZUPDATEDAT = ZUPDATEDAT + 1",
                    "DELETE FROM ZRECEIPT WHERE ZRESULTREVISION = 2"] {
            let candidate = try detachedCopy(from: database, markerSource: source)
            try tamper(candidate, sql: sql)
            try RepositoryStorage.integrity(candidate.appendingPathComponent("GuestRepository.sqlite"))
            let before = try storeFiles(in: candidate)
            XCTAssertThrowsError(try GuestLocalRepository(controlledDirectory: candidate, identity: owner,
                                                           mode: .openExisting, protection: .synthetic({ _ in })), sql) {
                XCTAssertEqual($0 as? GuestRepositoryError, .invalidState)
            }
            XCTAssertEqual(try storeFiles(in: candidate), before, sql)
        }
    }

    private func storeFiles(in directory: URL) throws -> [String: Data] {
        var files: [String: Data] = [:]
        for name in try FileManager.default.contentsOfDirectory(atPath: directory.path) {
            files[name] = try Data(contentsOf: directory.appendingPathComponent(name))
        }
        return files
    }

    func testV2ReceiptSchemaHasNoHistoricalPayloadOrTime() async throws {
        let owner = identity(); let source = try location(); let repo = try repository(source, owner)
        let record = RecordID(rawValue: UUID())!
        let first = mutation(owner, record: record, payload: Data("first synthetic value".utf8))
        _ = try await repo.apply(first)
        _ = try await repo.apply(mutation(owner, record: record, payload: Data("later synthetic value".utf8)))
        let copy = try detachedCopy(from: source.appendingPathComponent("GuestRepository.sqlite"), markerSource: source)
        var db: OpaquePointer?
        guard sqlite3_open_v2(copy.appendingPathComponent("GuestRepository.sqlite").path, &db, SQLITE_OPEN_READWRITE, nil) == SQLITE_OK,
              let db else { throw GuestRepositoryError.unavailable }
        defer { sqlite3_close(db) }
        var statement: OpaquePointer?
        guard sqlite3_prepare_v2(db, "PRAGMA table_info(ZRECEIPT)", -1, &statement, nil) == SQLITE_OK,
              let statement else { throw GuestRepositoryError.unavailable }
        defer { sqlite3_finalize(statement) }
        var columns = Set<String>()
        while sqlite3_step(statement) == SQLITE_ROW {
            guard let text = sqlite3_column_text(statement, 1) else { throw GuestRepositoryError.invalidState }
            columns.insert(String(cString: text))
        }
        XCTAssertEqual(columns, ["Z_PK", "Z_ENT", "Z_OPT", "ZCOMMANDID", "ZWORKSPACEID", "ZRECORDID",
                                 "ZRESULTREVISION", "ZSTATUS", "ZDIGESTVERSION", "ZFINGERPRINT"])
        let replay = try await repo.apply(first)
        XCTAssertEqual(replay.status, .alreadyApplied)
        XCTAssertEqual(replay.revision, 1)
        let current = try await repo.read(record)
        XCTAssertEqual(current?.payload, Data("later synthetic value".utf8))
        withExtendedLifetime(repo) {}
    }
    func testV1SiblingAndMarkerArePreserved() async throws {
        let owner = identity(); let target = try location()
        let prior = target.deletingLastPathComponent().appendingPathComponent("GuestLocalRepositoryV1", isDirectory: true)
        try FileManager.default.createDirectory(at: prior, withIntermediateDirectories: false)
        let sentinel = prior.appendingPathComponent("sentinel")
        let bytes = Data("synthetic V1 data".utf8); try bytes.write(to: sentinel)
        XCTAssertThrowsError(try repository(target, owner)) { XCTAssertEqual($0 as? GuestRepositoryError, .unsupportedVersion) }
        XCTAssertFalse(FileManager.default.fileExists(atPath: target.path))
        XCTAssertEqual(try Data(contentsOf: sentinel), bytes)

        let source = try location(); let repo = try repository(source, owner)
        _ = try await repo.apply(mutation(owner, record: RecordID(rawValue: UUID())!))
        let copy = try detachedCopy(from: source.appendingPathComponent("GuestRepository.sqlite"), markerSource: source)
        let marker = copy.appendingPathComponent("repository.version")
        let old = Data("guest-local-repository:1\nworkspace:\(owner.workspaceID.rawValue.uuidString.lowercased())\ndevice:\(owner.deviceID.rawValue.uuidString.lowercased())\n".utf8)
        let file = try FileHandle(forWritingTo: marker); try file.truncate(atOffset: 0); try file.write(contentsOf: old); try file.close()
        let database = copy.appendingPathComponent("GuestRepository.sqlite")
        let databaseBefore = try Data(contentsOf: database)
        XCTAssertThrowsError(try repository(copy, owner, mode: .openExisting)) { XCTAssertEqual($0 as? GuestRepositoryError, .unsupportedVersion) }
        XCTAssertEqual(try Data(contentsOf: marker), old)
        XCTAssertEqual(try Data(contentsOf: database), databaseBefore)
        withExtendedLifetime(repo) {}
    }
    #if targetEnvironment(simulator)
    func testPlatformVerifierFailsClosedWithoutSimulatorProtectionMetadata() throws {
        let path = try location()
        XCTAssertThrowsError(try GuestLocalRepository(syntheticDirectoryWithPlatformVerifier: path, identity: identity(), mode: .createFresh)) {
            XCTAssertEqual($0 as? GuestRepositoryError, .unavailable)
        }
        XCTAssertFalse(FileManager.default.fileExists(atPath: path.appendingPathComponent("GuestRepository.sqlite").path))
    }
    #endif
}
#endif
