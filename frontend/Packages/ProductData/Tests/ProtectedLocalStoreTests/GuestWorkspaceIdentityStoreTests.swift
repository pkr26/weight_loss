#if DEBUG
import DomainTypes
import Foundation
import XCTest
@testable import ProtectedLocalStore

@MainActor
final class GuestWorkspaceIdentityStoreTests: XCTestCase {
    private func location() throws -> URL {
        let root = ProcessInfo.processInfo.environment["WL_GUEST_IDENTITY_TEST_ROOT"].map {
            URL(fileURLWithPath: $0, isDirectory: true)
        } ?? FileManager.default.temporaryDirectory
        let parent = root.appendingPathComponent("guest-identity-test-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: false)
        return parent.appendingPathComponent("store", isDirectory: true)
    }
    private func store(_ directory: URL) throws -> GuestWorkspaceIdentityStore {
        try GuestWorkspaceIdentityStore(syntheticDirectory: directory, protectionCheck: { _ in })
    }
    func testCreateAndLoadReturnStableUUIDv4Identifiers() throws {
        let directory = try location()
        let identity = try store(directory).createFresh()
        XCTAssertEqual(identity, try store(directory).loadExisting())
        XCTAssertNotEqual(identity.workspaceID.rawValue, identity.deviceID.rawValue)
        XCTAssertEqual(identity.workspaceID.rawValue.uuid.6 >> 4, 4)
        XCTAssertEqual(identity.deviceID.rawValue.uuid.6 >> 4, 4)
        XCTAssertEqual(identity.workspaceID.rawValue.uuid.8 & 0xc0, 0x80)
        XCTAssertEqual(identity.deviceID.rawValue.uuid.8 & 0xc0, 0x80)
        XCTAssertThrowsError(try store(directory).createFresh()) { XCTAssertEqual($0 as? GuestIdentityError, .invalidState) }
        for name in [".identity.lock", "identity.v1"] {
            var url = directory.appendingPathComponent(name)
            url.removeCachedResourceValue(forKey: .isExcludedFromBackupKey)
            XCTAssertEqual(try url.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup, true)
        }
    }
    func testAbsentLoadDoesNotCreateAnything() throws {
        let directory = try location()
        XCTAssertThrowsError(try store(directory).loadExisting())
        XCTAssertFalse(FileManager.default.fileExists(atPath: directory.path))
    }
    func testPartialAndUnknownItemsFailClosedWithoutChangingIdentity() throws {
        for missing in [".identity.lock", "identity.v1"] {
            let directory = try location()
            _ = try store(directory).createFresh()
            let untouched = directory.appendingPathComponent(missing == ".identity.lock" ? "identity.v1" : ".identity.lock")
            let before = try Data(contentsOf: untouched)
            try FileManager.default.removeItem(at: directory.appendingPathComponent(missing))
            XCTAssertThrowsError(try store(directory).loadExisting())
            XCTAssertThrowsError(try store(directory).createFresh())
            XCTAssertEqual(try Data(contentsOf: untouched), before)
        }
        let directory = try location()
        _ = try store(directory).createFresh()
        let identityURL = directory.appendingPathComponent("identity.v1")
        let before = try Data(contentsOf: identityURL)
        let unknown = directory.appendingPathComponent("unexpected")
        try Data("leave alone".utf8).write(to: unknown)
        XCTAssertThrowsError(try store(directory).loadExisting())
        XCTAssertEqual(try Data(contentsOf: identityURL), before)
        XCTAssertEqual(try Data(contentsOf: unknown), Data("leave alone".utf8))
    }
    func testCorruptionAndUnknownVersionPreserveFile() throws {
        let cases: [(String, GuestIdentityError)] = [
            ("guest-identity:2\nworkspace:x\ndevice:y\n", .unsupportedVersion),
            ("guest-identity:1\nworkspace:x\ndevice:y\n", .invalidState),
            ("truncated", .invalidState)
        ]
        for (text, expected) in cases {
            let directory = try location()
            _ = try store(directory).createFresh()
            let target = directory.appendingPathComponent("identity.v1")
            let bytes = Data(text.utf8)
            let handle = try FileHandle(forWritingTo: target)
            try handle.truncate(atOffset: 0)
            try handle.write(contentsOf: bytes)
            try handle.close()
            XCTAssertThrowsError(try store(directory).loadExisting()) { XCTAssertEqual($0 as? GuestIdentityError, expected) }
            XCTAssertEqual(try Data(contentsOf: target), bytes)
        }
    }
    func testPreRenameFailureLeavesPartialStateAndPostRenameIsIndeterminate() throws {
        let early: [GuestIdentityFailurePoint] = [.afterDirectory, .afterLock, .afterPending, .afterWrite]
        for point in early {
            let directory = try location()
            XCTAssertThrowsError(try store(directory).createFresh(injecting: point)) { XCTAssertEqual($0 as? GuestIdentityError, .unavailable) }
            XCTAssertThrowsError(try store(directory).loadExisting())
            XCTAssertThrowsError(try store(directory).createFresh())
        }
        for point in [GuestIdentityFailurePoint.afterRename, .afterDirectorySync] {
            let directory = try location()
            XCTAssertThrowsError(try store(directory).createFresh(injecting: point)) { XCTAssertEqual($0 as? GuestIdentityError, .indeterminate) }
            let identity = try store(directory).loadExisting()
            XCTAssertEqual(identity, try store(directory).loadExisting())
            XCTAssertThrowsError(try store(directory).createFresh())
        }
    }
    func testProtectionFailureAndRemovedExclusionFailClosed() throws {
        let directory = try location()
        _ = try store(directory).createFresh()
        let fail = try GuestWorkspaceIdentityStore(syntheticDirectory: directory, protectionCheck: { _ in throw GuestIdentityError.unavailable })
        XCTAssertThrowsError(try fail.loadExisting())
        var otherURL = URL(fileURLWithPath: directory.path, isDirectory: true)
        var values = URLResourceValues()
        values.isExcludedFromBackup = false
        try otherURL.setResourceValues(values)
        XCTAssertThrowsError(try store(directory).loadExisting())
    }
    func testConcurrentCreatorsHaveOneWinner() async throws {
        let directory = try location()
        let instance = try store(directory)
        let results = await withTaskGroup(of: Bool.self) { group in
            for _ in 0..<12 { group.addTask { (try? instance.createFresh()) != nil } }
            var collected: [Bool] = []
            for await value in group { collected.append(value) }
            return collected
        }
        XCTAssertEqual(results.filter { $0 }.count, 1)
        _ = try instance.loadExisting()
    }

    #if targetEnvironment(simulator)
    func testPlatformVerifierFailsClosedWithoutSimulatorProtectionMetadata() throws {
        let directory = try location()
        let instance = try GuestWorkspaceIdentityStore(syntheticDirectoryWithPlatformVerifier: directory)
        XCTAssertThrowsError(try instance.createFresh()) { XCTAssertEqual($0 as? GuestIdentityError, .unavailable) }
        XCTAssertFalse(FileManager.default.fileExists(atPath: directory.appendingPathComponent("identity.v1").path))
    }
    #endif
}
#endif
