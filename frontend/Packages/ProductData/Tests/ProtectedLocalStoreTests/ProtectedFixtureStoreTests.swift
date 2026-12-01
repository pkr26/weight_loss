import Foundation
import CoreData
import SQLite3
import SwiftData
import XCTest
@testable import ProtectedLocalStore

#if DEBUG
private enum IncompatibleFixtureSchema: VersionedSchema {
    // Same declared version as V1, but a different model: the entity hashes,
    // not just a version string, must prevent silent automatic migration.
    static let versionIdentifier = Schema.Version(1, 0, 0)
    static var models: [any PersistentModel.Type] { [Alien.self] }

    @Model
    final class Alien {
        var unrelated: String
        init(unrelated: String) { self.unrelated = unrelated }
    }
}

@MainActor
final class ProtectedFixtureStoreTests: XCTestCase {
    private struct SyntheticFailure: Error {}

    private func parentDirectory() throws -> URL {
        // Store handles and locks intentionally survive until test-process exit.
        // The invoking harness may remove this dedicated root after process exit.
        let root = ProcessInfo.processInfo.environment["WL_P2_TEST_ROOT"].map {
            URL(fileURLWithPath: $0, isDirectory: true)
        } ?? FileManager.default.temporaryDirectory
        let parent = root.appendingPathComponent("protected-store-tests-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: false)
        return parent
    }

    /// Detach a coherent synthetic DB/WAL/SHM snapshot from an unrelated live
    /// staging container. No connection ever opens the copied fixture path.
    private func detachedFixture(parent: URL, incompatible: Bool = false) throws -> URL {
        let staging = parent.appendingPathComponent("staging", isDirectory: true)
        let directory = parent.appendingPathComponent("fixture", isDirectory: true)
        try FileManager.default.createDirectory(at: staging, withIntermediateDirectories: false)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: false)
        var folder = directory
        var values = URLResourceValues()
        values.isExcludedFromBackup = true
        try folder.setResourceValues(values)
        let schema = incompatible ? Schema(versionedSchema: IncompatibleFixtureSchema.self)
                                  : Schema(versionedSchema: BootstrapFixtureSchemaV1.self)
        let source = staging.appendingPathComponent("source.sqlite")
        let configuration = ModelConfiguration("SyntheticBootstrap", schema: schema, url: source,
                                               allowsSave: true, cloudKitDatabase: .none)
        let container = try ModelContainer(for: schema, configurations: [configuration])
        let context = ModelContext(container)
        if incompatible {
            context.insert(IncompatibleFixtureSchema.Alien(unrelated: "synthetic sentinel"))
        } else {
            context.insert(BootstrapFixtureSchemaV1.Fixture(id: UUID(), sequence: 42))
        }
        try context.save()
        for suffix in ["", "-wal", "-shm"] {
            let file = staging.appendingPathComponent("source.sqlite" + suffix)
            guard FileManager.default.fileExists(atPath: file.path) else { continue }
            try FileManager.default.copyItem(at: file, to: directory.appendingPathComponent("SyntheticFixture.sqlite" + suffix))
        }
        try Data("synthetic-schema:1.0.0\n".utf8).write(to: directory.appendingPathComponent("bootstrap.version"))
        for name in try FileManager.default.contentsOfDirectory(atPath: directory.path) {
            var target = directory.appendingPathComponent(name)
            var fileValues = URLResourceValues()
            fileValues.isExcludedFromBackup = true
            try target.setResourceValues(fileValues)
        }
        withExtendedLifetime(container) {}
        return directory
    }

    func testSyntheticStorePersistsInProcessAndExcludesCurrentFiles() async throws {
        let parent = try parentDirectory()
        let directory = parent.appendingPathComponent("fixture", isDirectory: true)
        var store: ProtectedFixtureStore? = try ProtectedFixtureStore(syntheticDirectory: directory, protectionCheck: { _ in })
        try await store?.writeSyntheticFixture(sequence: 17)
        try await store?.writeSyntheticFixture(sequence: 3)
        let initial = try await store?.readSyntheticFixtureSequences()
        XCTAssertEqual(initial, [3, 17])
        let names = try FileManager.default.contentsOfDirectory(atPath: directory.path)
        XCTAssertTrue(names.contains("SyntheticFixture.sqlite"))
        for name in names {
            XCTAssertEqual(try directory.appendingPathComponent(name).resourceValues(forKeys: [.isExcludedFromBackupKey])
                .isExcludedFromBackup, true, name)
        }
        store = nil
        // SwiftData teardown has no documented synchronous close. The lock and
        // container remain alive, so same-process reopen must fail closed.
        XCTAssertThrowsError(try ProtectedFixtureStore(syntheticDirectory: directory, protectionCheck: { _ in })) { error in
            XCTAssertEqual(error as? ProtectedFixtureStoreError, .busy)
        }
    }

    func testProtectionFailureFailsClosedAndRetainsDirectory() throws {
        let parent = try parentDirectory()
        let directory = parent.appendingPathComponent("fixture", isDirectory: true)
        XCTAssertThrowsError(try ProtectedFixtureStore(syntheticDirectory: directory, protectionCheck: { _ in
            throw SyntheticFailure()
        })) { error in XCTAssertEqual(error as? ProtectedFixtureStoreError, .unavailable) }
        XCTAssertTrue(FileManager.default.fileExists(atPath: directory.path))
        XCTAssertFalse(FileManager.default.fileExists(atPath: directory.appendingPathComponent("SyntheticFixture.sqlite").path))
    }

    func testSecondOpenIsRejectedWhileStoreIsActive() throws {
        let parent = try parentDirectory()
        let directory = parent.appendingPathComponent("fixture", isDirectory: true)
        let first = try ProtectedFixtureStore(syntheticDirectory: directory, protectionCheck: { _ in })
        XCTAssertThrowsError(try ProtectedFixtureStore(syntheticDirectory: directory, protectionCheck: { _ in })) { error in
            XCTAssertEqual(error as? ProtectedFixtureStoreError, .busy)
        }
        withExtendedLifetime(first) {}
    }

    func testPostOpenVerificationFailureKeepsLeaseUntilProcessExit() throws {
        let parent = try parentDirectory()
        let directory = parent.appendingPathComponent("fixture", isDirectory: true)
        XCTAssertThrowsError(try ProtectedFixtureStore(syntheticDirectory: directory, protectionCheck: { url in
            if url.lastPathComponent == "SyntheticFixture.sqlite" { throw SyntheticFailure() }
        })) { error in XCTAssertEqual(error as? ProtectedFixtureStoreError, .unavailable) }
        XCTAssertTrue(FileManager.default.fileExists(atPath: directory.appendingPathComponent("SyntheticFixture.sqlite").path))
        XCTAssertThrowsError(try ProtectedFixtureStore(syntheticDirectory: directory, protectionCheck: { _ in })) { error in
            XCTAssertEqual(error as? ProtectedFixtureStoreError, .busy)
        }
    }

    func testUnknownVersionIsRejectedWithoutChangingDatabase() throws {
        let parent = try parentDirectory()
        let directory = try detachedFixture(parent: parent)
        let database = directory.appendingPathComponent("SyntheticFixture.sqlite")
        let before = try Data(contentsOf: database)
        let marker = directory.appendingPathComponent("bootstrap.version")
        let future = Data("synthetic-schema:2.0.0\n".utf8)
        try future.write(to: marker)
        var excludedMarker = marker
        var values = URLResourceValues()
        values.isExcludedFromBackup = true
        try excludedMarker.setResourceValues(values)
        XCTAssertThrowsError(try ProtectedFixtureStore(syntheticDirectory: directory, protectionCheck: { _ in })) { error in
            XCTAssertEqual(error as? ProtectedFixtureStoreError, .unsupportedVersion)
        }
        XCTAssertEqual(try Data(contentsOf: database), before)
        XCTAssertEqual(try Data(contentsOf: marker), future)
    }

    func testUnknownFileIsRejectedWithoutDeletion() throws {
        let parent = try parentDirectory()
        let directory = try detachedFixture(parent: parent)
        let extra = directory.appendingPathComponent("unexpected")
        let bytes = Data("synthetic sentinel".utf8)
        try bytes.write(to: extra)
        XCTAssertThrowsError(try ProtectedFixtureStore(syntheticDirectory: directory, protectionCheck: { _ in })) { error in
            XCTAssertEqual(error as? ProtectedFixtureStoreError, .invalidState)
        }
        XCTAssertEqual(try Data(contentsOf: extra), bytes)
    }

    func testSyntheticInjectionRejectsPathOutsideTemporaryDirectory() {
        XCTAssertThrowsError(try ProtectedFixtureStore(syntheticDirectory: URL(fileURLWithPath: "/"), protectionCheck: { _ in })) { error in
            XCTAssertEqual(error as? ProtectedFixtureStoreError, .invalidState)
        }
    }

    func testRecheckDetectsBackupExclusionRemovedThroughAnotherURL() async throws {
        let parent = try parentDirectory()
        let directory = parent.appendingPathComponent("fixture", isDirectory: true)
        let store = try ProtectedFixtureStore(syntheticDirectory: directory, protectionCheck: { _ in })
        try await store.recheckProtection()
        var independentURL = URL(fileURLWithPath: directory.path, isDirectory: true)
        var values = URLResourceValues()
        values.isExcludedFromBackup = false
        try independentURL.setResourceValues(values)
        do {
            try await store.recheckProtection()
            XCTFail("The removed backup exclusion must be detected.")
        } catch {
            XCTAssertEqual(error as? ProtectedFixtureStoreError, .unavailable)
        }
        // Once protection verification has failed, this handle stays invalid
        // even if an external process restores the hint.
        values.isExcludedFromBackup = true
        try independentURL.setResourceValues(values)
        do {
            try await store.recheckProtection()
            XCTFail("An invalidated handle must not resume access.")
        } catch {
            XCTAssertEqual(error as? ProtectedFixtureStoreError, .unavailable)
        }
    }

    func testCorruptDatabaseAndSidecarsAreNotDeletedOnFailure() throws {
        let parent = try parentDirectory()
        let directory = try detachedFixture(parent: parent)

        let database = directory.appendingPathComponent("SyntheticFixture.sqlite")
        let wal = directory.appendingPathComponent("SyntheticFixture.sqlite-wal")
        let shm = directory.appendingPathComponent("SyntheticFixture.sqlite-shm")
        let sentinels: [(URL, Data)] = [(database, Data("corrupt synthetic database".utf8)),
                                         (wal, Data("synthetic wal".utf8)),
                                         (shm, Data("synthetic shm".utf8))]
        for (url, data) in sentinels {
            try data.write(to: url)
            var target = url
            var values = URLResourceValues()
            values.isExcludedFromBackup = true
            try target.setResourceValues(values)
        }
        XCTAssertThrowsError(try ProtectedFixtureStore(syntheticDirectory: directory, protectionCheck: { _ in }))
        for (url, data) in sentinels {
            XCTAssertEqual(try Data(contentsOf: url), data)
        }
    }

    func testIncompatibleActualSchemaWithExpectedMarkerFailsWithoutChangingStore() throws {
        let parent = try parentDirectory()
        let directory = try detachedFixture(parent: parent, incompatible: true)
        let database = directory.appendingPathComponent("SyntheticFixture.sqlite")
        let files = ["", "-wal", "-shm"].map { directory.appendingPathComponent("SyntheticFixture.sqlite" + $0) }
            .filter { FileManager.default.fileExists(atPath: $0.path) }
        XCTAssertTrue(files.contains(database))
        let before = try files.map { try Data(contentsOf: $0) }
        XCTAssertThrowsError(try ProtectedFixtureStore(syntheticDirectory: directory, protectionCheck: { _ in }))
        XCTAssertEqual(try files.map { try Data(contentsOf: $0) }, before)
    }

    func testIncompatibleStoreWithLiveWALDoesNotRewriteAnyOriginalFile() throws {
        let parent = try parentDirectory()
        let directory = parent.appendingPathComponent("fixture", isDirectory: true)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: false)
        var folder = directory
        var folderValues = URLResourceValues()
        folderValues.isExcludedFromBackup = true
        try folder.setResourceValues(folderValues)
        let marker = directory.appendingPathComponent("bootstrap.version")
        try Data("synthetic-schema:1.0.0\n".utf8).write(to: marker)
        var markerURL = marker
        var markerValues = URLResourceValues()
        markerValues.isExcludedFromBackup = true
        try markerURL.setResourceValues(markerValues)
        let databaseURL = directory.appendingPathComponent("SyntheticFixture.sqlite")
        let schema = Schema(versionedSchema: IncompatibleFixtureSchema.self)
        let config = ModelConfiguration("Alien", schema: schema, url: databaseURL,
                                        allowsSave: true, cloudKitDatabase: .none)
        let container = try ModelContainer(for: schema, configurations: [config])
        let context = ModelContext(container)
        context.insert(IncompatibleFixtureSchema.Alien(unrelated: "synthetic WAL fixture"))
        try context.save()
        let walURL = directory.appendingPathComponent("SyntheticFixture.sqlite-wal")
        let shmURL = directory.appendingPathComponent("SyntheticFixture.sqlite-shm")
        XCTAssertTrue(FileManager.default.fileExists(atPath: walURL.path))
        XCTAssertGreaterThan(try Data(contentsOf: walURL).count, 32)
        for url in [databaseURL, walURL, shmURL] {
            var target = url
            var values = URLResourceValues()
            values.isExcludedFromBackup = true
            try target.setResourceValues(values)
        }
        let before = try [databaseURL, walURL, shmURL].map { try Data(contentsOf: $0) }
        XCTAssertThrowsError(try ProtectedFixtureStore(syntheticDirectory: directory, protectionCheck: { _ in }))
        let after = try [databaseURL, walURL, shmURL].map { try Data(contentsOf: $0) }
        XCTAssertEqual(after, before)
        withExtendedLifetime(container) {}
    }

    func testDataPageCorruptionWithIntactMetadataFailsWithoutRewritingOriginal() throws {
        let parent = try parentDirectory()
        let directory = parent.appendingPathComponent("fixture", isDirectory: true)
        let staging = parent.appendingPathComponent("staging", isDirectory: true)
        try FileManager.default.createDirectory(at: staging, withIntermediateDirectories: false)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: false)
        var directoryURL = directory
        var directoryValues = URLResourceValues()
        directoryValues.isExcludedFromBackup = true
        try directoryURL.setResourceValues(directoryValues)
        let schema = Schema(versionedSchema: BootstrapFixtureSchemaV1.self)
        let sourceURL = staging.appendingPathComponent("source.sqlite")
        let config = ModelConfiguration("SyntheticBootstrap", schema: schema, url: sourceURL,
                                        allowsSave: true, cloudKitDatabase: .none)
        let container = try ModelContainer(for: schema, migrationPlan: BootstrapFixtureMigrationPlan.self,
                                           configurations: [config])
        let context = ModelContext(container)
        context.insert(BootstrapFixtureSchemaV1.Fixture(id: UUID(), sequence: 42))
        try context.save()
        let databaseURL = directory.appendingPathComponent("SyntheticFixture.sqlite")
        for suffix in ["", "-wal", "-shm"] {
            let source = staging.appendingPathComponent("source.sqlite" + suffix)
            guard FileManager.default.fileExists(atPath: source.path) else { continue }
            let destination = directory.appendingPathComponent("SyntheticFixture.sqlite" + suffix)
            try FileManager.default.copyItem(at: source, to: destination)
        }
        let marker = directory.appendingPathComponent("bootstrap.version")
        try Data("synthetic-schema:1.0.0\n".utf8).write(to: marker)
        for name in try FileManager.default.contentsOfDirectory(atPath: directory.path) {
            var target = directory.appendingPathComponent(name)
            var values = URLResourceValues()
            values.isExcludedFromBackup = true
            try target.setResourceValues(values)
        }

        var database: OpaquePointer?
        XCTAssertEqual(sqlite3_open_v2(databaseURL.path, &database, SQLITE_OPEN_READWRITE, nil), SQLITE_OK)
        guard let database else { return XCTFail("Synthetic SQLite database did not open.") }
        // Move committed data from WAL into the main database before corrupting
        // its page; otherwise a valid WAL frame can legitimately supersede it.
        XCTAssertEqual(sqlite3_wal_checkpoint_v2(database, nil, SQLITE_CHECKPOINT_TRUNCATE, nil, nil), SQLITE_OK)
        var statement: OpaquePointer?
        XCTAssertEqual(sqlite3_prepare_v2(database,
            "SELECT rootpage FROM sqlite_master WHERE type='table' AND name='ZFIXTURE'",
            -1, &statement, nil), SQLITE_OK)
        guard let statement else { sqlite3_close(database); return XCTFail("Synthetic table missing.") }
        XCTAssertEqual(sqlite3_step(statement), SQLITE_ROW)
        let rootPage = Int(sqlite3_column_int(statement, 0))
        sqlite3_finalize(statement)
        sqlite3_close(database)
        XCTAssertGreaterThan(rootPage, 1)

        var bytes = try Data(contentsOf: databaseURL)
        let encodedPageSize = Int(bytes[16]) * 256 + Int(bytes[17])
        let pageSize = encodedPageSize == 1 ? 65_536 : encodedPageSize
        let offset = (rootPage - 1) * pageSize
        guard pageSize > 0, offset < bytes.count else { return XCTFail("Unexpected SQLite page layout.") }
        bytes[offset] = 0 // Invalid b-tree page type; metadata remains intact.
        try bytes.write(to: databaseURL)
        var freshURL = databaseURL
        var values = URLResourceValues()
        values.isExcludedFromBackup = true
        try freshURL.setResourceValues(values)
        let metadata = try NSPersistentStoreCoordinator.metadataForPersistentStore(
            ofType: NSSQLiteStoreType, at: databaseURL, options: [NSReadOnlyPersistentStoreOption: true])
        XCTAssertNotNil(metadata[NSStoreModelVersionHashesKey])
        let before = try Data(contentsOf: databaseURL)
        XCTAssertThrowsError(try ProtectedFixtureStore(syntheticDirectory: directory, protectionCheck: { _ in }))
        XCTAssertEqual(try Data(contentsOf: databaseURL), before)
        withExtendedLifetime(container) {}
    }

    func testInterruptedPreflightDirectoryIsNotAdoptedOrDeleted() throws {
        let parent = try parentDirectory()
        let directory = try detachedFixture(parent: parent)
        let interrupted = directory.appendingPathComponent(".schema-preflight-interrupted", isDirectory: true)
        try FileManager.default.createDirectory(at: interrupted, withIntermediateDirectories: false)
        let sentinel = interrupted.appendingPathComponent("synthetic")
        try Data("retained".utf8).write(to: sentinel)
        XCTAssertThrowsError(try ProtectedFixtureStore(syntheticDirectory: directory, protectionCheck: { _ in }))
        XCTAssertEqual(try Data(contentsOf: sentinel), Data("retained".utf8))
    }

    func testPreflightDoesNotDeleteUnexpectedEntries() throws {
        let parent = try parentDirectory()
        let directory = try detachedFixture(parent: parent)
        XCTAssertThrowsError(try ProtectedFixtureStore(syntheticDirectory: directory, protectionCheck: { url in
            if url.lastPathComponent.hasPrefix(".schema-preflight-") {
                try Data("unknown synthetic entry".utf8).write(to: url.appendingPathComponent("unexpected"))
            }
        })) { error in XCTAssertEqual(error as? ProtectedFixtureStoreError, .invalidState) }
        let leftover = try FileManager.default.contentsOfDirectory(at: parent, includingPropertiesForKeys: nil)
            .first { $0.lastPathComponent.hasPrefix(".schema-preflight-") }
        let scratch = try XCTUnwrap(leftover)
        XCTAssertEqual(try Data(contentsOf: scratch.appendingPathComponent("unexpected")),
                       Data("unknown synthetic entry".utf8))
    }

    #if targetEnvironment(simulator)
    func testPlatformVerifierFailsClosedWhenSimulatorLacksProtectionMetadata() throws {
        let parent = try parentDirectory()
        let directory = parent.appendingPathComponent("fixture", isDirectory: true)
        XCTAssertThrowsError(try ProtectedFixtureStore(syntheticDirectoryWithPlatformVerifier: directory)) { error in
            XCTAssertEqual(error as? ProtectedFixtureStoreError, .unavailable)
        }
        XCTAssertFalse(FileManager.default.fileExists(atPath: directory.appendingPathComponent("SyntheticFixture.sqlite").path))
    }
    #endif
}
#endif
