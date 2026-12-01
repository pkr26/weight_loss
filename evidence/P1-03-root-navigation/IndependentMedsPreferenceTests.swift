import Foundation
import XCTest
@testable import FastingApp

private enum HarnessError: Error { case unavailable }
private actor FakePreferenceStore: MedsPreferenceStoring {
    var value: Bool
    let failsLoad: Bool
    let failsSave: Bool
    init(value: Bool = false, failsLoad: Bool = false, failsSave: Bool = false) {
        self.value = value; self.failsLoad = failsLoad; self.failsSave = failsSave
    }
    func load() async throws -> Bool { if failsLoad { throw HarnessError.unavailable }; return value }
    func save(_ enabled: Bool) async throws { if failsSave { throw HarnessError.unavailable }; value = enabled }
}

final class IndependentMedsPreferenceTests: XCTestCase {
    @MainActor
    func testModelUnavailableAndFailedWritesPreserveLastCommittedValue() async throws {
        let unavailable = MedsPreferenceModel(store: FakePreferenceStore(failsLoad: true))
        await unavailable.load()
        XCTAssertEqual(unavailable.state, .unavailable)
        XCTAssertFalse(unavailable.enabled)
        await unavailable.change(to: true)
        XCTAssertFalse(unavailable.enabled)

        let offStore = FakePreferenceStore(failsSave: true)
        let off = MedsPreferenceModel(store: offStore)
        await off.load(); XCTAssertEqual(off.state, .ready); XCTAssertFalse(off.enabled)
        await off.change(to: true)
        XCTAssertEqual(off.state, .unavailable); XCTAssertFalse(off.enabled)
        let offSaved = try await offStore.load(); XCTAssertFalse(offSaved)

        let onStore = FakePreferenceStore(value: true, failsSave: true)
        let on = MedsPreferenceModel(store: onStore)
        await on.load(); XCTAssertTrue(on.enabled)
        await on.change(to: false)
        XCTAssertEqual(on.state, .unavailable); XCTAssertTrue(on.enabled)
        let onSaved = try await onStore.load(); XCTAssertTrue(onSaved)
    }

    func testRealStoreProtectedPersistenceAndAttributes() async throws {
        let directory = FileManager.default.temporaryDirectory.appendingPathComponent("IndependentMeds-\(UUID().uuidString)", isDirectory: true)
        defer { try? FileManager.default.removeItem(at: directory) }
        let first = ProtectedMedsPreferenceStore(directory: directory, verification: { _ in })
        let absent = try await first.load(); XCTAssertFalse(absent)
        try await first.save(true)
        let second = ProtectedMedsPreferenceStore(directory: directory, verification: { _ in })
        let restored = try await second.load(); XCTAssertTrue(restored)
        let file = directory.appendingPathComponent("medication-mode.json")
        for url in [directory, file] {
            let attributes = try FileManager.default.attributesOfItem(atPath: url.path)
            XCTAssertNil(attributes[.protectionKey], "Simulator does not expose protection metadata")
            let resource = try url.resourceValues(forKeys: [.isExcludedFromBackupKey])
            XCTAssertEqual(resource.isExcludedFromBackup, true)
        }
        let filePermissions = try FileManager.default.attributesOfItem(atPath: file.path)[.posixPermissions] as? NSNumber
        let dirPermissions = try FileManager.default.attributesOfItem(atPath: directory.path)[.posixPermissions] as? NSNumber
        XCTAssertEqual(filePermissions?.intValue, 0o600)
        XCTAssertEqual(dirPermissions?.intValue, 0o700)
        try await second.save(false)
        let restoredFalse = try await ProtectedMedsPreferenceStore(directory: directory, verification: { _ in }).load()
        XCTAssertFalse(restoredFalse)
    }

    func testCorruptUnsupportedAndOversizedDataAreUnavailable() async throws {
        let directory = FileManager.default.temporaryDirectory.appendingPathComponent("IndependentMeds-\(UUID().uuidString)", isDirectory: true)
        defer { try? FileManager.default.removeItem(at: directory) }
        let store = ProtectedMedsPreferenceStore(directory: directory, verification: { _ in })
        try await store.save(true)
        let url = directory.appendingPathComponent("medication-mode.json")
        for bytes in [Data("broken".utf8), Data("{\"version\":99,\"enabled\":true}".utf8), Data(repeating: 32, count: 1025)] {
            let handle = try FileHandle(forWritingTo: url)
            try handle.truncate(atOffset: 0); try handle.write(contentsOf: bytes); try handle.close()
            do { _ = try await store.load(); XCTFail("Invalid record must fail closed") } catch { }
        }
    }

    func testStrictStoreFailsClosedWhenProtectionMetadataUnavailable() async throws {
        let directory = FileManager.default.temporaryDirectory.appendingPathComponent("IndependentMeds-\(UUID().uuidString)", isDirectory: true)
        defer { try? FileManager.default.removeItem(at: directory) }
        let strict = ProtectedMedsPreferenceStore(directory: directory)
        do { _ = try await strict.load(); XCTFail("Missing simulator protection metadata must fail closed") } catch { }
        do { try await strict.save(true); XCTFail("Missing simulator protection metadata must fail closed") } catch { }
        XCTAssertFalse(FileManager.default.fileExists(atPath: directory.appendingPathComponent("medication-mode.json").path))
    }

    func testFailedStagedWritePreservesCommittedRecord() async throws {
        let directory = FileManager.default.temporaryDirectory.appendingPathComponent("IndependentMeds-\(UUID().uuidString)", isDirectory: true)
        defer { try? FileManager.default.removeItem(at: directory) }
        let permissive = ProtectedMedsPreferenceStore(directory: directory, verification: { _ in })
        try await permissive.save(true)
        let failing = ProtectedMedsPreferenceStore(directory: directory, verification: { url in
            if url.lastPathComponent.hasSuffix(".tmp") { throw HarnessError.unavailable }
        })
        do { try await failing.save(false); XCTFail("Injected staged write verification failure must fail") } catch { }
        let restored = try await permissive.load()
        XCTAssertTrue(restored)
        let contents = try FileManager.default.contentsOfDirectory(atPath: directory.path)
        XCTAssertEqual(contents, ["medication-mode.json"])
    }

    func testRealFilesystemReadAndWriteFailure() async throws {
        let parent = FileManager.default.temporaryDirectory.appendingPathComponent("IndependentMeds-\(UUID().uuidString)")
        defer { try? FileManager.default.removeItem(at: parent) }
        try Data("not a directory".utf8).write(to: parent)
        let store = ProtectedMedsPreferenceStore(directory: parent)
        do { _ = try await store.load(); XCTFail("Load from file path must fail") } catch { }
        do { try await store.save(true); XCTFail("Save to file path must fail") } catch { }
    }
}
