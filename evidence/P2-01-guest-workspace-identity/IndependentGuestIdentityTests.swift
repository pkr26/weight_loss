import Darwin
import DomainTypes
import Foundation
import XCTest
@testable import ProtectedLocalStore

#if DEBUG
final class IndependentGuestIdentityTests: XCTestCase {
    private struct InjectedFailure: Error {}
    private let manager = FileManager.default

    private func makeParent() throws -> URL {
        let root = ProcessInfo.processInfo.environment["WL_GUEST_INDEPENDENT_ROOT"].map {
            URL(fileURLWithPath: $0, isDirectory: true)
        } ?? manager.temporaryDirectory
        let result = root.appendingPathComponent("guest-independent-" + UUID().uuidString, isDirectory: true)
        try manager.createDirectory(at: result, withIntermediateDirectories: false)
        return result
    }

    private func store(_ directory: URL) throws -> GuestWorkspaceIdentityStore {
        try GuestWorkspaceIdentityStore(syntheticDirectory: directory, protectionCheck: { _ in })
    }

    private func exclude(_ url: URL, _ excluded: Bool = true) throws {
        var item = URL(fileURLWithPath: url.path, isDirectory: url.hasDirectoryPath)
        var values = URLResourceValues()
        values.isExcludedFromBackup = excluded
        try item.setResourceValues(values)
    }

    private func contents(_ directory: URL) throws -> [String: Data] {
        let names = try manager.contentsOfDirectory(atPath: directory.path)
        return try Dictionary(uniqueKeysWithValues: names.map { name in
            (name, try Data(contentsOf: directory.appendingPathComponent(name)))
        })
    }

    private func assertUUIDv4(_ value: UUID, file: StaticString = #filePath, line: UInt = #line) {
        let bytes = value.uuid
        XCTAssertEqual(bytes.6 >> 4, 4, file: file, line: line)
        XCTAssertEqual(bytes.8 & 0xC0, 0x80, file: file, line: line)
    }

    func testExplicitFreshCreationAndStableLoad() throws {
        let parent = try makeParent()
        let directory = parent.appendingPathComponent("identity", isDirectory: true)
        let instance = try store(directory)
        let first = try instance.createFresh()
        assertUUIDv4(first.workspaceID.rawValue)
        assertUUIDv4(first.deviceID.rawValue)
        XCTAssertNotEqual(first.workspaceID.rawValue, first.deviceID.rawValue)
        XCTAssertEqual(try instance.loadExisting(), first)
        let before = try contents(directory)
        XCTAssertThrowsError(try instance.createFresh()) { error in
            XCTAssertEqual(error as? GuestIdentityError, .invalidState)
        }
        XCTAssertEqual(try contents(directory), before)
        XCTAssertEqual(try instance.loadExisting(), first)
        let files = try manager.contentsOfDirectory(at: directory, includingPropertiesForKeys: nil)
        XCTAssertEqual(Set(files.map(\.lastPathComponent)), [".identity.lock", "identity.v1"])
        for item in [directory] + files {
            let fresh = URL(fileURLWithPath: item.path, isDirectory: item.hasDirectoryPath)
            XCTAssertEqual(try fresh.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup, true)
        }
    }

    func testAbsentLoadFailsWithoutCreatingAnything() throws {
        let parent = try makeParent()
        let directory = parent.appendingPathComponent("absent", isDirectory: true)
        let instance = try store(directory)
        XCTAssertThrowsError(try instance.loadExisting())
        XCTAssertFalse(manager.fileExists(atPath: directory.path))
        XCTAssertEqual(try manager.contentsOfDirectory(atPath: parent.path), [])
    }

    func testWholeDirectoryLossIsNotSilentlyTreatedAsNewIdentity() throws {
        let parent = try makeParent()
        let directory = parent.appendingPathComponent("identity", isDirectory: true)
        let instance = try store(directory)
        _ = try instance.createFresh()
        // No operation/file handle is live when createFresh returns. This is an
        // isolated synthetic fixture, not a user directory.
        try manager.removeItem(at: directory)
        XCTAssertThrowsError(try instance.loadExisting())
        XCTAssertFalse(manager.fileExists(atPath: directory.path))
        // This cannot tell first install from complete sandbox erasure; only an
        // explicit future lifecycle decision may authorize createFresh.
    }

    func testPrecommitFailureStagesNeverRegenerateAndPreserveResidue() throws {
        let stages: [GuestIdentityFailurePoint] = [.afterDirectory, .afterLock, .afterPending, .afterWrite]
        for stage in stages {
            let parent = try makeParent()
            let directory = parent.appendingPathComponent("identity", isDirectory: true)
            let instance = try store(directory)
            XCTAssertThrowsError(try instance.createFresh(injecting: stage)) { error in
                XCTAssertEqual(error as? GuestIdentityError, .unavailable)
            }
            let before = try contents(directory)
            XCTAssertThrowsError(try instance.loadExisting())
            XCTAssertThrowsError(try instance.createFresh())
            XCTAssertEqual(try contents(directory), before)
            XCTAssertFalse(manager.fileExists(atPath: directory.appendingPathComponent("identity.v1").path))
        }
    }

    func testPendingFilesArePrivateAndExcludedBeforeAnyPayloadWrite() throws {
        let parent = try makeParent()
        let directory = parent.appendingPathComponent("identity", isDirectory: true)
        let instance = try store(directory)
        XCTAssertThrowsError(try instance.createFresh(injecting: .afterPending))
        let pending = directory.appendingPathComponent(".identity.pending")
        let lock = directory.appendingPathComponent(".identity.lock")
        XCTAssertEqual(try Data(contentsOf: pending), Data())
        for item in [directory, lock, pending] {
            var info = stat()
            XCTAssertEqual(lstat(item.path, &info), 0)
            XCTAssertEqual(info.st_uid, getuid())
            XCTAssertEqual(info.st_mode & 0o077, 0)
            let fresh = URL(fileURLWithPath: item.path, isDirectory: item == directory)
            XCTAssertEqual(try fresh.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup, true)
            let attrs = try manager.attributesOfItem(atPath: item.path)
            print("INDEPENDENT_SYNTHETIC_PROTECTION_ATTRIBUTE \(item.lastPathComponent): \(String(describing: attrs[.protectionKey]))")
        }
    }

    func testPostRenameIndeterminateCanBeLoadedWithoutRegeneration() throws {
        for stage in [GuestIdentityFailurePoint.afterRename, .afterDirectorySync] {
            let parent = try makeParent()
            let directory = parent.appendingPathComponent("identity", isDirectory: true)
            let instance = try store(directory)
            XCTAssertThrowsError(try instance.createFresh(injecting: stage)) { error in
                XCTAssertEqual(error as? GuestIdentityError, .indeterminate)
            }
            let before = try contents(directory)
            let recovered = try instance.loadExisting()
            assertUUIDv4(recovered.workspaceID.rawValue)
            assertUUIDv4(recovered.deviceID.rawValue)
            XCTAssertEqual(try instance.loadExisting(), recovered)
            XCTAssertThrowsError(try instance.createFresh())
            XCTAssertEqual(try contents(directory), before)
        }
    }

    func testMissingIdentityOrLockNeverCausesRegeneration() throws {
        for name in ["identity.v1", ".identity.lock"] {
            let parent = try makeParent()
            let directory = parent.appendingPathComponent("identity", isDirectory: true)
            let instance = try store(directory)
            _ = try instance.createFresh()
            try manager.removeItem(at: directory.appendingPathComponent(name))
            let before = try contents(directory)
            XCTAssertThrowsError(try instance.loadExisting())
            XCTAssertThrowsError(try instance.createFresh())
            XCTAssertEqual(try contents(directory), before)
            XCTAssertFalse(manager.fileExists(atPath: directory.appendingPathComponent(name).path))
        }
    }

    func testCorruptAndUnsupportedIdentityDataAreNotOverwrittenOrLogged() throws {
        let examples: [(String, GuestIdentityError)] = [
            ("guest-identity:2\nworkspace:00000000-0000-4000-8000-000000000001\ndevice:00000000-0000-4000-8000-000000000002\n", .unsupportedVersion),
            ("guest-identity:1\nworkspace:00000000-0000-1000-8000-000000000001\ndevice:00000000-0000-4000-8000-000000000002\n", .invalidState),
            ("guest-identity:1\nworkspace:00000000-0000-4000-8000-000000000001\ndevice:LEAK_CANARY\n", .invalidState),
            ("guest-identity:1\nworkspace:00000000-0000-4000-8000-000000000001\ndevice:00000000-0000-4000-8000-000000000002\nextra:1\n", .invalidState),
            ("guest-identity:1\nworkspace:00000000-0000-4000-8000-000000000001\ndevice:00000000-0000-4000-8000-00000000000A\n", .invalidState),
            (String(repeating: "X", count: 257), .invalidState)
        ]
        for (content, expected) in examples {
            let parent = try makeParent()
            let directory = parent.appendingPathComponent("identity", isDirectory: true)
            let instance = try store(directory)
            _ = try instance.createFresh()
            let file = directory.appendingPathComponent("identity.v1")
            let bytes = Data(content.utf8)
            try bytes.write(to: file)
            try exclude(file)
            XCTAssertThrowsError(try instance.loadExisting()) { error in
                XCTAssertEqual(error as? GuestIdentityError, expected)
                XCTAssertFalse(String(reflecting: error).contains("LEAK_CANARY"))
                XCTAssertFalse(String(reflecting: error).contains(directory.path))
            }
            XCTAssertEqual(try Data(contentsOf: file), bytes)
            XCTAssertThrowsError(try instance.createFresh())
            XCTAssertEqual(try Data(contentsOf: file), bytes)
        }
    }

    func testChangedBackupExclusionIsObservedThroughFreshURL() throws {
        let parent = try makeParent()
        let directory = parent.appendingPathComponent("identity", isDirectory: true)
        let instance = try store(directory)
        let original = try instance.createFresh()
        let file = directory.appendingPathComponent("identity.v1")
        let before = try Data(contentsOf: file)
        _ = try directory.resourceValues(forKeys: [.isExcludedFromBackupKey])
        try exclude(URL(fileURLWithPath: directory.path, isDirectory: true), false)
        XCTAssertThrowsError(try instance.loadExisting()) { error in
            XCTAssertEqual(error as? GuestIdentityError, .unavailable)
        }
        XCTAssertEqual(try Data(contentsOf: file), before)
        try exclude(URL(fileURLWithPath: directory.path, isDirectory: true))
        XCTAssertEqual(try instance.loadExisting(), original)
    }

    func testTransientVerifierFailurePreservesAndDoesNotRegenerateIdentity() throws {
        let parent = try makeParent()
        let directory = parent.appendingPathComponent("identity", isDirectory: true)
        let trigger = parent.appendingPathComponent("fail")
        let instance = try GuestWorkspaceIdentityStore(syntheticDirectory: directory, protectionCheck: { _ in
            if FileManager.default.fileExists(atPath: trigger.path) { throw InjectedFailure() }
        })
        let first = try instance.createFresh()
        let before = try contents(directory)
        try Data().write(to: trigger)
        XCTAssertThrowsError(try instance.loadExisting()) { error in
            XCTAssertEqual(error as? GuestIdentityError, .unavailable)
        }
        XCTAssertEqual(try contents(directory), before)
        try manager.removeItem(at: trigger)
        XCTAssertEqual(try instance.loadExisting(), first)
    }

    func testLinksToIdentityAreRejectedWithoutModifyingTarget() throws {
        for hardLink in [false, true] {
            let parent = try makeParent()
            let directory = parent.appendingPathComponent("identity", isDirectory: true)
            let instance = try store(directory)
            _ = try instance.createFresh()
            let file = directory.appendingPathComponent("identity.v1")
            let target = parent.appendingPathComponent("target")
            let data = try Data(contentsOf: file)
            try data.write(to: target)
            try exclude(target)
            try manager.removeItem(at: file)
            if hardLink {
                XCTAssertEqual(link(target.path, file.path), 0)
            } else {
                try manager.createSymbolicLink(at: file, withDestinationURL: target)
            }
            XCTAssertThrowsError(try instance.loadExisting())
            XCTAssertEqual(try Data(contentsOf: target), data)
            XCTAssertThrowsError(try instance.createFresh())
            XCTAssertEqual(try Data(contentsOf: target), data)
        }
    }

    func testPlatformVerifierOnSimulatorDoesNotInventProtection() throws {
        #if targetEnvironment(simulator)
        let parent = try makeParent()
        let directory = parent.appendingPathComponent("platform", isDirectory: true)
        let instance = try GuestWorkspaceIdentityStore(syntheticDirectoryWithPlatformVerifier: directory)
        do {
            _ = try instance.createFresh()
            let attrs = try manager.attributesOfItem(atPath: directory.path)
            XCTAssertEqual(attrs[.protectionKey] as? FileProtectionType, .complete)
        } catch {
            XCTAssertEqual(error as? GuestIdentityError, .unavailable)
            XCTAssertFalse(manager.fileExists(atPath: directory.appendingPathComponent("identity.v1").path))
        }
        #else
        throw XCTSkip("This case records observed iOS simulator metadata behavior.")
        #endif
    }
}
#endif
