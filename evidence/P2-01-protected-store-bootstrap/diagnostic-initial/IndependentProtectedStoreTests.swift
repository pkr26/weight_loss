import Foundation
import XCTest
import SwiftData
import Synchronization
import SQLite3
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
        let names = try FileManager.default.contentsOfDirectory(atPath: dir.path)
        let current = Set(names.map { dir.appendingPathComponent($0).path })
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
final class IndependentProtectedStoreTests: XCTestCase {
    private struct InjectedFailure: Error {}

    private func makeParent() throws -> URL {
        let url = FileManager.default.temporaryDirectory.appendingPathComponent("independent-store-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: url, withIntermediateDirectories: false)
        return url
    }

    private func exclude(_ url: URL) throws {
        var file = url
        var values = URLResourceValues()
        values.isExcludedFromBackup = true
        try file.setResourceValues(values)
    }

    private func assertExcluded(_ urls: [URL], file: StaticString = #filePath, line: UInt = #line) throws {
        for url in urls {
            XCTAssertEqual(try url.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup,
                           true, "backup exclusion \(url.lastPathComponent)", file: file, line: line)
        }
    }

    func testIndependentPersistenceAndCurrentFileExclusion() async throws {
        let parent = try makeParent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let dir = parent.appendingPathComponent("fixture", isDirectory: true)
        var instance: ProtectedFixtureStore? = try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { _ in })
        try await instance?.writeSyntheticFixture(sequence: 47)
        try await instance?.writeSyntheticFixture(sequence: -5)
        try await instance?.recheckProtection()
        let contents = try FileManager.default.contentsOfDirectory(at: dir, includingPropertiesForKeys: nil)
        XCTAssertTrue(contents.contains { $0.lastPathComponent == "SyntheticFixture.sqlite" })
        try assertExcluded([dir] + contents)
        instance = nil
        let reopened = try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { _ in })
        let values = try await reopened.readSyntheticFixtureSequences()
        XCTAssertEqual(values, [-5, 47])
    }

    func testVerifierFailsAfterSuccessfulSaveAndStoreCannotBeReused() async throws {
        let parent = try makeParent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let dir = parent.appendingPathComponent("fixture", isDirectory: true)
        let trigger = parent.appendingPathComponent("trigger")
        var instance: ProtectedFixtureStore? = try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { _ in
            if FileManager.default.fileExists(atPath: trigger.path) { throw InjectedFailure() }
        })
        try await instance?.writeSyntheticFixture(sequence: 91)
        try Data().write(to: trigger)
        do {
            try await instance?.recheckProtection()
            XCTFail("failed verifier must fail closed")
        } catch { XCTAssertEqual(error as? ProtectedFixtureStoreError, .unavailable) }
        try FileManager.default.removeItem(at: trigger)
        do {
            try await instance?.recheckProtection()
            XCTFail("invalidated store must not reopen itself")
        } catch { XCTAssertEqual(error as? ProtectedFixtureStoreError, .unavailable) }
        instance = nil
        let reopened = try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { _ in })
        let values = try await reopened.readSyntheticFixtureSequences()
        XCTAssertEqual(values, [91])
    }

    func testUnknownMarkerDoesNotModifyExistingFiles() async throws {
        let parent = try makeParent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let dir = parent.appendingPathComponent("fixture", isDirectory: true)
        var instance: ProtectedFixtureStore? = try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { _ in })
        try await instance?.writeSyntheticFixture(sequence: 70)
        instance = nil
        let marker = dir.appendingPathComponent("bootstrap.version")
        try Data("synthetic-schema:123.0.0\n".utf8).write(to: marker)
        try exclude(marker)
        let urls = try FileManager.default.contentsOfDirectory(at: dir, includingPropertiesForKeys: nil)
        let snapshots = try Dictionary(uniqueKeysWithValues: urls.map { ($0.lastPathComponent, try Data(contentsOf: $0)) })
        XCTAssertThrowsError(try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { _ in })) { error in
            XCTAssertEqual(error as? ProtectedFixtureStoreError, .unsupportedVersion)
        }
        for url in urls { XCTAssertEqual(try Data(contentsOf: url), snapshots[url.lastPathComponent], url.lastPathComponent) }
    }

    func testCorruptDatabaseAndExistingSidecarsAreNotOverwritten() async throws {
        let parent = try makeParent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let dir = parent.appendingPathComponent("fixture", isDirectory: true)
        var instance: ProtectedFixtureStore? = try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { _ in })
        try await instance?.writeSyntheticFixture(sequence: 17)
        instance = nil
        let database = dir.appendingPathComponent("SyntheticFixture.sqlite")
        let wal = dir.appendingPathComponent("SyntheticFixture.sqlite-wal")
        let shm = dir.appendingPathComponent("SyntheticFixture.sqlite-shm")
        let expected: [(URL, Data)] = [(database, Data("corrupt-database-sentinel".utf8)),
                                       (wal, Data("existing-wal-sentinel".utf8)),
                                       (shm, Data("existing-shm-sentinel".utf8))]
        for (url, data) in expected { try data.write(to: url); try exclude(url) }
        XCTAssertThrowsError(try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { _ in }))
        for (url, data) in expected { XCTAssertEqual(try Data(contentsOf: url), data, url.lastPathComponent) }
    }

    func testSimulatorPlatformVerifierDoesNotSilentlyBypassUnavailableProtection() throws {
        let parent = try makeParent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let dir = parent.appendingPathComponent("fixture", isDirectory: true)
        do {
            let store = try ProtectedFixtureStore(syntheticDirectoryWithPlatformVerifier: dir)
            let attrs = try FileManager.default.attributesOfItem(atPath: dir.path)
            XCTAssertEqual(attrs[.protectionKey] as? FileProtectionType, .complete)
            withExtendedLifetime(store) {}
        } catch {
            XCTAssertEqual(error as? ProtectedFixtureStoreError, .unavailable)
            XCTAssertFalse(FileManager.default.fileExists(atPath: dir.appendingPathComponent("SyntheticFixture.sqlite").path))
        }
    }

    func testMissingMarkerWithExistingStoreFailsWithoutOverwrite() async throws {
        let parent = try makeParent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let dir = parent.appendingPathComponent("fixture", isDirectory: true)
        var instance: ProtectedFixtureStore? = try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { _ in })
        try await instance?.writeSyntheticFixture(sequence: 42)
        instance = nil
        try FileManager.default.removeItem(at: dir.appendingPathComponent("bootstrap.version"))
        let database = dir.appendingPathComponent("SyntheticFixture.sqlite")
        let before = try Data(contentsOf: database)
        XCTAssertThrowsError(try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { _ in }))
        XCTAssertEqual(try Data(contentsOf: database), before)
    }

    func testBackupExclusionResetThroughDistinctURLInvalidatesStore() async throws {
        let parent = try makeParent()
        defer { try? FileManager.default.removeItem(at: parent) }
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
        do {
            try await store.recheckProtection()
            XCTFail("a changed on-disk exclusion attribute must fail closed")
        } catch { XCTAssertEqual(error as? ProtectedFixtureStoreError, .unavailable) }
    }

    func testDifferentSwiftDataSchemaWithValidMarkerFailsWithoutOverwrite() throws {
        let parent = try makeParent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let dir = parent.appendingPathComponent("fixture", isDirectory: true)
        try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: false)
        try exclude(dir)
        let marker = dir.appendingPathComponent("bootstrap.version")
        try Data("synthetic-schema:1.0.0\n".utf8).write(to: marker)
        try exclude(marker)
        let db = dir.appendingPathComponent("SyntheticFixture.sqlite")
        try createAlienStore(at: db)
        let files = try FileManager.default.contentsOfDirectory(at: dir, includingPropertiesForKeys: nil)
        for file in files { try exclude(file) }
        let snapshots = try Dictionary(uniqueKeysWithValues: files.map { ($0.lastPathComponent, try Data(contentsOf: $0)) })
        XCTAssertThrowsError(try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { _ in }),
                             "a different store schema must not be migrated implicitly")
        for file in files {
            XCTAssertEqual(try Data(contentsOf: file), snapshots[file.lastPathComponent], file.lastPathComponent)
        }
    }

    func testDifferentSchemaWithLiveWALLeavesAllOriginalBytesUnchanged() throws {
        let parent = try makeParent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let dir = parent.appendingPathComponent("fixture", isDirectory: true)
        try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: false)
        try exclude(dir)
        let marker = dir.appendingPathComponent("bootstrap.version")
        try Data("synthetic-schema:1.0.0\n".utf8).write(to: marker)
        try exclude(marker)
        let schema = Schema([IndependentAlienModel.self])
        let config = ModelConfiguration("LiveAlien", schema: schema,
                                        url: dir.appendingPathComponent("SyntheticFixture.sqlite"),
                                        allowsSave: true, cloudKitDatabase: .none)
        let container = try ModelContainer(for: schema, configurations: [config])
        let context = ModelContext(container)
        context.autosaveEnabled = false
        context.insert(IndependentAlienModel(content: "alien-live-wal-sentinel"))
        try context.save()
        let files = try FileManager.default.contentsOfDirectory(at: dir, includingPropertiesForKeys: nil)
        XCTAssertTrue(files.contains { $0.lastPathComponent == "SyntheticFixture.sqlite-wal" },
                      "fixture must exercise a live SQLite WAL")
        for file in files { try exclude(file) }
        let snapshots = try Dictionary(uniqueKeysWithValues: files.map { ($0.lastPathComponent, try Data(contentsOf: $0)) })
        XCTAssertThrowsError(try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { _ in }))
        for file in files {
            XCTAssertEqual(try Data(contentsOf: file), snapshots[file.lastPathComponent], file.lastPathComponent)
        }
        withExtendedLifetime((container, context)) {}
    }

    func testCorruptBTreeWithValidMetadataIsRejectedWithoutRewritingOriginal() async throws {
        let parent = try makeParent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let dir = parent.appendingPathComponent("fixture", isDirectory: true)
        var instance: ProtectedFixtureStore? = try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { _ in })
        try await instance?.writeSyntheticFixture(sequence: 77)
        instance = nil
        let db = dir.appendingPathComponent("SyntheticFixture.sqlite")
        var sqlite: OpaquePointer?
        XCTAssertEqual(sqlite3_open_v2(db.path, &sqlite, SQLITE_OPEN_READONLY, nil), SQLITE_OK)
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
    }

    func testScratchSnapshotAndReferenceFilesAreIndividuallyVerified() async throws {
        let parent = try makeParent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let dir = parent.appendingPathComponent("fixture", isDirectory: true)
        var instance: ProtectedFixtureStore? = try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { _ in })
        try await instance?.writeSyntheticFixture(sequence: 81)
        instance = nil
        let observations = IndependentPathObservations()
        let reopened = try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { url in
            var fresh = URL(fileURLWithPath: url.path, isDirectory: url.hasDirectoryPath)
            fresh.removeCachedResourceValue(forKey: .isExcludedFromBackupKey)
            guard try fresh.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup == true else {
                throw InjectedFailure()
            }
            try observations.record(url)
        })
        let (visited, finalListing) = observations.snapshot()
        XCTAssertTrue(visited.contains { $0.hasSuffix("/snapshot.sqlite") })
        XCTAssertTrue(visited.contains { $0.hasSuffix("/reference.sqlite") })
        XCTAssertTrue(finalListing.subtracting(visited).isEmpty,
                      "all remaining preflight files must have passed individual verification")
        let values = try await reopened.readSyntheticFixtureSequences()
        XCTAssertEqual(values, [81])
    }

    func testUnexpectedScratchFileIsPreservedAndOriginalIsNotOverwritten() async throws {
        let parent = try makeParent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let dir = parent.appendingPathComponent("fixture", isDirectory: true)
        var initial: ProtectedFixtureStore? = try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { _ in })
        try await initial?.writeSyntheticFixture(sequence: 27)
        initial = nil
        let database = dir.appendingPathComponent("SyntheticFixture.sqlite")
        let before = try Data(contentsOf: database)
        let sentinel = Data("independent-unknown-synthetic".utf8)
        XCTAssertThrowsError(try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { url in
            if url.lastPathComponent.hasPrefix(".schema-preflight-") {
                try sentinel.write(to: url.appendingPathComponent("unrecognized-sentinel"))
            }
        }))
        let scratchDirs = try FileManager.default.contentsOfDirectory(at: dir, includingPropertiesForKeys: nil)
            .filter { $0.lastPathComponent.hasPrefix(".schema-preflight-") }
        XCTAssertEqual(scratchDirs.count, 1)
        let scratch = try XCTUnwrap(scratchDirs.first)
        XCTAssertEqual(try Data(contentsOf: scratch.appendingPathComponent("unrecognized-sentinel")), sentinel)
        XCTAssertEqual(try Data(contentsOf: database), before)
    }

    func testFailureAfterOriginalOpenPreservesPriorSyntheticRecord() async throws {
        let parent = try makeParent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let dir = parent.appendingPathComponent("fixture", isDirectory: true)
        let trigger = parent.appendingPathComponent("preflight-observed")
        var initial: ProtectedFixtureStore? = try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { _ in })
        try await initial?.writeSyntheticFixture(sequence: 63)
        initial = nil
        let marker = dir.appendingPathComponent("bootstrap.version")
        let markerBefore = try Data(contentsOf: marker)
        XCTAssertThrowsError(try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { url in
            if url.lastPathComponent.hasPrefix(".schema-preflight-") {
                try Data().write(to: trigger)
            } else if url.path == dir.resolvingSymlinksInPath().path && FileManager.default.fileExists(atPath: trigger.path) {
                throw InjectedFailure()
            }
        }))
        XCTAssertEqual(try Data(contentsOf: marker), markerBefore)
        let reopened = try ProtectedFixtureStore(syntheticDirectory: dir, protectionCheck: { _ in })
        let values = try await reopened.readSyntheticFixtureSequences()
        XCTAssertEqual(values, [63])
    }

    private func createAlienStore(at url: URL) throws {
        let schema = Schema([IndependentAlienModel.self])
        let config = ModelConfiguration("Alien", schema: schema, url: url,
                                        allowsSave: true, cloudKitDatabase: .none)
        let container = try ModelContainer(for: schema, configurations: [config])
        let context = ModelContext(container)
        context.autosaveEnabled = false
        context.insert(IndependentAlienModel(content: "synthetic-other-schema"))
        try context.save()
    }
}
#endif
