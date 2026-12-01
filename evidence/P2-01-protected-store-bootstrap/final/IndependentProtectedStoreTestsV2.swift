import Foundation
import SQLite3
import SwiftData
import Synchronization
import XCTest
@testable import ProtectedLocalStore

#if DEBUG
@Model
final class IndependentAlienModel {
    var content: String
    init(content: String) { self.content = content }
}

private final class IndependentPathObservations: Sendable {
    private struct State: Sendable {
        var visited = Set<String>()
        var lastScratchListing = Set<String>()
    }
    private let lock = Mutex(State())

    func record(_ url: URL) throws {
        let dir = url.lastPathComponent.hasPrefix(".schema-preflight-") ? url : url.deletingLastPathComponent()
        guard dir.lastPathComponent.hasPrefix(".schema-preflight-") else { return }
        let current = Set(try FileManager.default.contentsOfDirectory(atPath: dir.path).map {
            dir.appendingPathComponent($0).path
        })
        lock.withLock { state in
            state.visited.insert(url.path)
            state.lastScratchListing = current
        }
    }

    func snapshot() -> (Set<String>, Set<String>) {
        lock.withLock { ($0.visited, $0.lastScratchListing) }
    }
}

@MainActor
final class IndependentProtectedStoreTestsV2: XCTestCase {
    private struct InjectedFailure: Error {}
    private let manager = FileManager.default
    private let markerContents = Data("synthetic-schema:1.0.0\n".utf8)

    private func makeParent() throws -> URL {
        let root = ProcessInfo.processInfo.environment["WL_P2_INDEPENDENT_ROOT"].map {
            URL(fileURLWithPath: $0, isDirectory: true)
        } ?? manager.temporaryDirectory
        let url = root.appendingPathComponent("independent-store-v2-" + UUID().uuidString, isDirectory: true)
        try manager.createDirectory(at: url, withIntermediateDirectories: false)
        // Deliberately retained until the simulator test process has exited.
        return url
    }

    private func exclude(_ url: URL) throws {
        var item = url
        var values = URLResourceValues()
        values.isExcludedFromBackup = true
        try item.setResourceValues(values)
    }

    private func makeDetachedDirectory(_ parent: URL) throws -> URL {
        let result = parent.appendingPathComponent("detached", isDirectory: true)
        try manager.createDirectory(at: result, withIntermediateDirectories: false)
        try exclude(result)
        return result
    }

    private func writeMarker(_ directory: URL, _ contents: Data? = nil) throws {
        let marker = directory.appendingPathComponent("bootstrap.version")
        try (contents ?? markerContents).write(to: marker)
        try exclude(marker)
    }

    /// Copies a consistent snapshot of a live synthetic store, including committed WAL.
    /// The SQLite backup target is not a live source store and is never a user database.
    private func detachedSnapshot(from source: URL, to destination: URL) throws {
        let sourceURL = source.appendingPathComponent("SyntheticFixture.sqlite")
        let destinationURL = destination.appendingPathComponent("SyntheticFixture.sqlite")
        var sourceDB: OpaquePointer?
        guard sqlite3_open_v2(sourceURL.path, &sourceDB, SQLITE_OPEN_READONLY, nil) == SQLITE_OK,
              let sourceDB else { throw InjectedFailure() }
        defer { sqlite3_close(sourceDB) }
        var targetDB: OpaquePointer?
        guard sqlite3_open_v2(destinationURL.path, &targetDB, SQLITE_OPEN_READWRITE | SQLITE_OPEN_CREATE, nil) == SQLITE_OK,
              let targetDB else { throw InjectedFailure() }
        defer { sqlite3_close(targetDB) }
        guard let backup = sqlite3_backup_init(targetDB, "main", sourceDB, "main") else { throw InjectedFailure() }
        let result = sqlite3_backup_step(backup, -1)
        let finished = sqlite3_backup_finish(backup)
        guard result == SQLITE_DONE && finished == SQLITE_OK else { throw InjectedFailure() }
        try exclude(destinationURL)
        try writeMarker(destination)
    }

    private func seedAndSnapshot(_ parent: URL, sequence: Int = 137) async throws -> (ProtectedFixtureStore, URL) {
        let source = parent.appendingPathComponent("source", isDirectory: true)
        let store = try ProtectedFixtureStore(syntheticDirectory: source, protectionCheck: { _ in })
        try await store.writeSyntheticFixture(sequence: sequence)
        let destination = try makeDetachedDirectory(parent)
        try detachedSnapshot(from: source, to: destination)
        return (store, destination)
    }

    private func contents(_ dir: URL) throws -> [URL] {
        try manager.contentsOfDirectory(at: dir, includingPropertiesForKeys: nil)
    }

    private func snapshots(_ files: [URL]) throws -> [String: Data] {
        try Dictionary(uniqueKeysWithValues: files.map { ($0.lastPathComponent, try Data(contentsOf: $0)) })
    }

    func testSyntheticWriteAndCurrentFilesExcludedAndSameProcessReopenDenied() async throws {
        let parent = try makeParent()
        let dir = parent.appendingPathComponent("fixture", isDirectory: true)
        var store: ProtectedFixtureStore? = try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { _ in })
        try await store?.writeSyntheticFixture(sequence: 47)
        try await store?.writeSyntheticFixture(sequence: -5)
        let records = try await store?.readSyntheticFixtureSequences()
        XCTAssertEqual(records, [-5, 47])
        try await store?.recheckProtection()
        let files = try contents(dir)
        XCTAssertTrue(files.contains { $0.lastPathComponent == "SyntheticFixture.sqlite" })
        for item in [dir] + files {
            XCTAssertEqual(try item.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup, true)
        }
        store = nil
        XCTAssertThrowsError(try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { _ in })) { error in
            XCTAssertEqual(error as? ProtectedFixtureStoreError, .busy)
        }
    }

    func testSimulatorVerifierNeverBypassesMissingProtectionMetadata() throws {
        #if targetEnvironment(simulator)
        let parent = try makeParent()
        let dir = parent.appendingPathComponent("platform", isDirectory: true)
        do {
            let store = try ProtectedFixtureStore(syntheticDirectoryWithPlatformVerifier: dir)
            let attrs = try manager.attributesOfItem(atPath: dir.path)
            XCTAssertEqual(attrs[.protectionKey] as? FileProtectionType, .complete)
            withExtendedLifetime(store) {}
        } catch {
            XCTAssertEqual(error as? ProtectedFixtureStoreError, .unavailable)
            XCTAssertFalse(manager.fileExists(atPath: dir.appendingPathComponent("SyntheticFixture.sqlite").path))
        }
        #else
        let parent = try makeParent()
        let dir = parent.appendingPathComponent("platform", isDirectory: true)
        do {
            let store = try ProtectedFixtureStore(syntheticDirectoryWithPlatformVerifier: dir)
            let attrs = try manager.attributesOfItem(atPath: dir.path)
            XCTAssertEqual(attrs[.protectionKey] as? FileProtectionType, .complete)
            withExtendedLifetime(store) {}
        } catch {
            XCTAssertEqual(error as? ProtectedFixtureStoreError, .unavailable)
            if manager.fileExists(atPath: dir.appendingPathComponent("SyntheticFixture.sqlite").path) {
                XCTAssertTrue(manager.fileExists(atPath: dir.appendingPathComponent("bootstrap.version").path))
                print("HOST_PLATFORM_DENIAL_LEFT_SYNTHETIC_SQLITE_AND_MARKER")
            }
        }
        #endif
    }

    func testExclusionResetViaDifferentURLInvalidatesOpenStore() async throws {
        let parent = try makeParent()
        let dir = parent.appendingPathComponent("fixture", isDirectory: true)
        let store = try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { _ in })
        try await store.writeSyntheticFixture(sequence: 55)
        let first = URL(fileURLWithPath: dir.path, isDirectory: true)
        XCTAssertEqual(try first.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup, true)
        var second = URL(fileURLWithPath: dir.path, isDirectory: true)
        var values = URLResourceValues()
        values.isExcludedFromBackup = false
        try second.setResourceValues(values)
        XCTAssertEqual(try URL(fileURLWithPath: dir.path, isDirectory: true)
            .resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup, false)
        do { try await store.recheckProtection(); XCTFail("changed exclusion must fail closed") }
        catch { XCTAssertEqual(error as? ProtectedFixtureStoreError, .unavailable) }
        try exclude(dir)
        do { try await store.recheckProtection(); XCTFail("invalidated handle must remain unavailable") }
        catch { XCTAssertEqual(error as? ProtectedFixtureStoreError, .unavailable) }
    }

    func testInjectedRecheckFailureInvalidatesEvenWhenVerifierRecovers() async throws {
        let parent = try makeParent()
        let dir = parent.appendingPathComponent("fixture", isDirectory: true)
        let trigger = parent.appendingPathComponent("trigger")
        let store = try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { _ in
            if FileManager.default.fileExists(atPath: trigger.path) { throw InjectedFailure() }
        })
        try await store.writeSyntheticFixture(sequence: 91)
        try Data().write(to: trigger)
        do { try await store.recheckProtection(); XCTFail("verifier failure must fail closed") }
        catch { XCTAssertEqual(error as? ProtectedFixtureStoreError, .unavailable) }
        try manager.removeItem(at: trigger)
        do { try await store.recheckProtection(); XCTFail("invalidated handle must remain unavailable") }
        catch { XCTAssertEqual(error as? ProtectedFixtureStoreError, .unavailable) }
    }

    func testUnknownMarkerOnDetachedValidDatabasePreservesBytes() async throws {
        let parent = try makeParent()
        let (source, dir) = try await seedAndSnapshot(parent)
        let marker = dir.appendingPathComponent("bootstrap.version")
        let future = Data("synthetic-schema:123.0.0\n".utf8)
        try future.write(to: marker)
        try exclude(marker)
        let files = try contents(dir)
        let before = try snapshots(files)
        XCTAssertThrowsError(try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { _ in })) { error in
            XCTAssertEqual(error as? ProtectedFixtureStoreError, .unsupportedVersion)
        }
        for file in files { XCTAssertEqual(try Data(contentsOf: file), before[file.lastPathComponent]) }
        withExtendedLifetime(source) {}
    }

    func testMissingMarkerOnDetachedValidDatabasePreservesBytes() async throws {
        let parent = try makeParent()
        let (source, dir) = try await seedAndSnapshot(parent)
        try manager.removeItem(at: dir.appendingPathComponent("bootstrap.version"))
        let database = dir.appendingPathComponent("SyntheticFixture.sqlite")
        let before = try Data(contentsOf: database)
        XCTAssertThrowsError(try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { _ in }))
        XCTAssertEqual(try Data(contentsOf: database), before)
        withExtendedLifetime(source) {}
    }

    func testCorruptDatabaseAndSidecarsPreserved() throws {
        let parent = try makeParent()
        let dir = try makeDetachedDirectory(parent)
        try writeMarker(dir)
        let expected: [(String, Data)] = [("SyntheticFixture.sqlite", Data("corrupt-database-sentinel".utf8)),
                                          ("SyntheticFixture.sqlite-wal", Data("existing-wal-sentinel".utf8)),
                                          ("SyntheticFixture.sqlite-shm", Data("existing-shm-sentinel".utf8))]
        for (name, value) in expected { let url = dir.appendingPathComponent(name); try value.write(to: url); try exclude(url) }
        XCTAssertThrowsError(try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { _ in }))
        for (name, value) in expected { XCTAssertEqual(try Data(contentsOf: dir.appendingPathComponent(name)), value) }
    }

    func testDifferentSchemaWithValidMarkerPreservesDetachedDatabase() throws {
        let parent = try makeParent()
        let source = parent.appendingPathComponent("alien", isDirectory: true)
        try manager.createDirectory(at: source, withIntermediateDirectories: false)
        let schema = Schema([IndependentAlienModel.self])
        let config = ModelConfiguration("Alien", schema: schema, url: source.appendingPathComponent("SyntheticFixture.sqlite"),
                                        allowsSave: true, cloudKitDatabase: .none)
        let container = try ModelContainer(for: schema, configurations: [config])
        let context = ModelContext(container)
        context.insert(IndependentAlienModel(content: "synthetic-other-schema"))
        try context.save()
        let destination = try makeDetachedDirectory(parent)
        try detachedSnapshot(from: source, to: destination)
        let files = try contents(destination)
        let before = try snapshots(files)
        XCTAssertThrowsError(try ProtectedFixtureStore(syntheticDirectory: destination, protectionCheck: { _ in }))
        for file in files { XCTAssertEqual(try Data(contentsOf: file), before[file.lastPathComponent]) }
        withExtendedLifetime((container, context)) {}
    }

    func testDifferentSchemaWithLiveWALPreservesAllOriginalFiles() throws {
        let parent = try makeParent()
        let dir = try makeDetachedDirectory(parent)
        try writeMarker(dir)
        let schema = Schema([IndependentAlienModel.self])
        let config = ModelConfiguration("LiveAlien", schema: schema, url: dir.appendingPathComponent("SyntheticFixture.sqlite"),
                                        allowsSave: true, cloudKitDatabase: .none)
        let container = try ModelContainer(for: schema, configurations: [config])
        let context = ModelContext(container)
        context.autosaveEnabled = false
        context.insert(IndependentAlienModel(content: "synthetic-live-wal"))
        try context.save()
        let files = try contents(dir)
        XCTAssertTrue(files.contains { $0.lastPathComponent == "SyntheticFixture.sqlite-wal" })
        for file in files { try exclude(file) }
        let before = try snapshots(files)
        XCTAssertThrowsError(try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { _ in }))
        for file in files { XCTAssertEqual(try Data(contentsOf: file), before[file.lastPathComponent]) }
        withExtendedLifetime((container, context)) {}
    }

    func testCorruptBTreeWithValidMetadataPreservesOriginal() async throws {
        let parent = try makeParent()
        let (source, dir) = try await seedAndSnapshot(parent, sequence: 77)
        let db = dir.appendingPathComponent("SyntheticFixture.sqlite")
        var sqlite: OpaquePointer?
        // This is a detached synthetic copy. A read-write open permits SQLite to
        // create any WAL/SHM needed for this fixture inspection, then closes it
        // before we corrupt and snapshot the target for the product test.
        XCTAssertEqual(sqlite3_open_v2(db.path, &sqlite, SQLITE_OPEN_READWRITE, nil), SQLITE_OK)
        guard let sqlite else { return XCTFail("could not inspect synthetic fixture") }
        var statement: OpaquePointer?
        let sql = "SELECT rootpage FROM sqlite_master WHERE type='table' AND name LIKE 'Z%FIXTURE%' LIMIT 1"
        XCTAssertEqual(sqlite3_prepare_v2(sqlite, sql, -1, &statement, nil), SQLITE_OK)
        guard let statement else { sqlite3_close(sqlite); return XCTFail("fixture table query failed") }
        XCTAssertEqual(sqlite3_step(statement), SQLITE_ROW)
        let rootPage = Int(sqlite3_column_int(statement, 0))
        sqlite3_finalize(statement)
        sqlite3_close(sqlite)
        XCTAssertGreaterThan(rootPage, 1)
        var bytes = try Data(contentsOf: db)
        let pageField = (Int(bytes[16]) << 8) | Int(bytes[17])
        let pageSize = pageField == 1 ? 65_536 : pageField
        let offset = (rootPage - 1) * pageSize
        XCTAssertLessThan(offset, bytes.count)
        guard offset < bytes.count else { return }
        bytes[offset] = 0
        try bytes.write(to: db)
        try exclude(db)
        XCTAssertThrowsError(try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { _ in }))
        XCTAssertEqual(try Data(contentsOf: db), bytes)
        withExtendedLifetime(source) {}
    }

    func testScratchSnapshotFilesIndividuallyVerified() async throws {
        let parent = try makeParent()
        let (source, dir) = try await seedAndSnapshot(parent, sequence: 81)
        let observations = IndependentPathObservations()
        let store = try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { url in
            var fresh = URL(fileURLWithPath: url.path, isDirectory: url.hasDirectoryPath)
            fresh.removeCachedResourceValue(forKey: .isExcludedFromBackupKey)
            guard try fresh.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup == true else {
                throw InjectedFailure()
            }
            try observations.record(url)
        })
        let (visited, finalListing) = observations.snapshot()
        XCTAssertTrue(visited.contains { $0.hasSuffix("/snapshot.sqlite") })
        XCTAssertTrue(finalListing.subtracting(visited).isEmpty,
                      "all remaining preflight files must have passed individual verification")
        let records = try await store.readSyntheticFixtureSequences()
        XCTAssertEqual(records, [81])
        withExtendedLifetime(source) {}
    }

    func testUnexpectedScratchFilePreservedAndDetachedOriginalUntouched() async throws {
        let parent = try makeParent()
        let (source, dir) = try await seedAndSnapshot(parent, sequence: 27)
        let db = dir.appendingPathComponent("SyntheticFixture.sqlite")
        let before = try Data(contentsOf: db)
        let sentinel = Data("independent-unknown-synthetic".utf8)
        XCTAssertThrowsError(try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { url in
            if url.lastPathComponent.hasPrefix(".schema-preflight-") {
                try sentinel.write(to: url.appendingPathComponent("unrecognized-sentinel"))
            }
        }))
        let scratch = try XCTUnwrap(try contents(parent).first { $0.lastPathComponent.hasPrefix(".schema-preflight-") })
        XCTAssertEqual(try Data(contentsOf: scratch.appendingPathComponent("unrecognized-sentinel")), sentinel)
        XCTAssertEqual(try Data(contentsOf: db), before)
        withExtendedLifetime(source) {}
    }
}
#endif
