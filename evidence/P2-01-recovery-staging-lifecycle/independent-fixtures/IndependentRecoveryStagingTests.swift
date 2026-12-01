import Darwin
import Foundation
import XCTest
@testable import ProtectedLocalStore

#if DEBUG
final class IndependentRecoveryStagingTests: XCTestCase {
    private let fm = FileManager.default
    private struct Denied: Error {}

    private func parent() throws -> URL {
        let root = ProcessInfo.processInfo.environment["WL_STAGING_INDEPENDENT_ROOT"].map { URL(fileURLWithPath: $0, isDirectory: true) } ?? fm.temporaryDirectory
        let result = root.appendingPathComponent("independent-staging-" + UUID().uuidString, isDirectory: true)
        try fm.createDirectory(at: result, withIntermediateDirectories: false)
        return result
    }
    private func store(_ root: URL) throws -> ProtectedRecoveryStaging {
        try ProtectedRecoveryStaging(syntheticRoot: root, protectionCheck: { _ in })
    }
    private func exclusion(_ item: URL, _ value: Bool = true) throws {
        var fresh = URL(fileURLWithPath: item.path, isDirectory: item.hasDirectoryPath)
        var values = URLResourceValues()
        values.isExcludedFromBackup = value
        try fresh.setResourceValues(values)
    }
    private func snapshot(_ root: URL) throws -> [String: Data] {
        let entries = try fm.contentsOfDirectory(at: root, includingPropertiesForKeys: nil)
        var result: [String: Data] = [:]
        for item in entries {
            var info = stat()
            XCTAssertEqual(lstat(item.path, &info), 0)
            if info.st_mode & S_IFMT == S_IFLNK {
                result[item.lastPathComponent] = Data(("symlink:" + (try fm.destinationOfSymbolicLink(atPath: item.path))).utf8)
            } else if info.st_mode & S_IFMT == S_IFDIR {
                result[item.lastPathComponent] = Data("directory".utf8)
            } else {
                result[item.lastPathComponent] = try Data(contentsOf: item)
            }
        }
        return result
    }

    // Build a detached test-owned fixture with no live lease, so a rejection
    // exercises validation rather than merely failing because a writer holds flock.
    private func detachedStage(in root: URL) throws -> (UUID, URL) {
        let id = UUID()
        let directory = root.appendingPathComponent("stage-" + id.uuidString.lowercased(), isDirectory: true)
        try fm.createDirectory(at: directory, withIntermediateDirectories: false)
        try exclusion(directory)
        let files = [
            ".stage.lock": "",
            "stage.version": "synthetic-stage:1:\(id.uuidString.lowercased())\n",
            "fixture.bin": "fixed synthetic staging fixture v1\n",
            "complete.version": "synthetic-stage-complete:1\n"
        ]
        for (name, data) in files {
            let file = directory.appendingPathComponent(name)
            try Data(data.utf8).write(to: file)
            try exclusion(file)
        }
        return (id, directory)
    }

    func testExplicitRootCreationAndMissingRoot() throws {
        let root = try parent().appendingPathComponent("root", isDirectory: true)
        let instance = try store(root)
        XCTAssertThrowsError(try instance.openExistingRoot())
        XCTAssertFalse(fm.fileExists(atPath: root.path))
        try instance.createFreshRoot()
        try instance.openExistingRoot()
        let before = try snapshot(root)
        XCTAssertEqual(Set(before.keys), [".root.lock", "root.version"])
        XCTAssertThrowsError(try instance.createFreshRoot())
        XCTAssertEqual(try snapshot(root), before)
    }

    func testCompletedSyntheticStageIsProtectedFromLiveOwnerCleanup() throws {
        let root = try parent().appendingPathComponent("root", isDirectory: true)
        let instance = try store(root)
        try instance.createFreshRoot()
        let id = try instance.createSyntheticStage()
        let directory = root.appendingPathComponent("stage-" + id.uuidString.lowercased(), isDirectory: true)
        let before = try snapshot(directory)
        XCTAssertEqual(Set(before.keys), [".stage.lock", "stage.version", "fixture.bin", "complete.version"])
        XCTAssertEqual(before["fixture.bin"], Data("fixed synthetic staging fixture v1\n".utf8))
        for item in [root, directory] + (try fm.contentsOfDirectory(at: directory, includingPropertiesForKeys: nil)) {
            let fresh = URL(fileURLWithPath: item.path, isDirectory: item.hasDirectoryPath)
            XCTAssertEqual(try fresh.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup, true)
        }
        XCTAssertThrowsError(try instance.cleanupSyntheticStage(id: id)) { error in
            XCTAssertEqual(error as? RecoveryStagingError, .busy)
        }
        XCTAssertEqual(try snapshot(directory), before)
    }

    func testPartialCreationIsPreserved() throws {
        for stage in [SyntheticStageFailure.afterDirectory, .afterLock, .afterMarker, .afterPayload, .afterCompletion] {
            let root = try parent().appendingPathComponent("root", isDirectory: true)
            let instance = try store(root)
            try instance.createFreshRoot()
            XCTAssertThrowsError(try instance.createSyntheticStage(injecting: stage))
            let names = try fm.contentsOfDirectory(atPath: root.path).filter { $0.hasPrefix("stage-") }
            let name = try XCTUnwrap(names.first)
            XCTAssertEqual(names.count, 1)
            let id = try XCTUnwrap(UUID(uuidString: String(name.dropFirst(6))))
            let directory = root.appendingPathComponent(name, isDirectory: true)
            let before = try snapshot(directory)
            XCTAssertThrowsError(try instance.cleanupSyntheticStage(id: id))
            XCTAssertEqual(try snapshot(directory), before)
        }
    }

    func testVerifierRunsBeforeFixtureBytesAreWritten() throws {
        let container = try parent()
        let root = container.appendingPathComponent("root", isDirectory: true)
        let observed = container.appendingPathComponent("observed")
        let instance = try ProtectedRecoveryStaging(syntheticRoot: root, protectionCheck: { item in
            guard item.lastPathComponent == "fixture.bin" else { return }
            let fresh = URL(fileURLWithPath: item.path)
            guard try fresh.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup == true,
                  try Data(contentsOf: fresh).isEmpty else { throw Denied() }
            var info = stat()
            guard lstat(item.path, &info) == 0, info.st_uid == getuid(), info.st_mode & 0o077 == 0 else { throw Denied() }
            try Data("pre-write verified".utf8).write(to: observed)
            throw Denied()
        })
        try instance.createFreshRoot()
        XCTAssertThrowsError(try instance.createSyntheticStage())
        XCTAssertEqual(try Data(contentsOf: observed), Data("pre-write verified".utf8))
        let name = try XCTUnwrap(fm.contentsOfDirectory(atPath: root.path).first { $0.hasPrefix("stage-") })
        let payload = root.appendingPathComponent(name).appendingPathComponent("fixture.bin")
        XCTAssertEqual(try Data(contentsOf: payload), Data())
    }

    func testUnknownAndAlteredEntriesCannotBeCleaned() throws {
        for alteration in ["extra-file", "extra-directory", "bad-version", "bad-payload", "missing-payload", "symlink", "hardlink"] {
            let container = try parent()
            let root = container.appendingPathComponent("root", isDirectory: true)
            let instance = try store(root)
            try instance.createFreshRoot()
            let (id, directory) = try detachedStage(in: root)
            let payload = directory.appendingPathComponent("fixture.bin")
            let outside = container.appendingPathComponent("outside")
            let outsideBytes = Data("synthetic outside sentinel".utf8)
            try outsideBytes.write(to: outside)
            switch alteration {
            case "extra-file": try Data("unknown".utf8).write(to: directory.appendingPathComponent("unknown"))
            case "extra-directory": try fm.createDirectory(at: directory.appendingPathComponent("unknown"), withIntermediateDirectories: false)
            case "bad-version": try Data("unknown version".utf8).write(to: directory.appendingPathComponent("stage.version")); try exclusion(directory.appendingPathComponent("stage.version"))
            case "bad-payload": try Data("not synthetic fixture".utf8).write(to: payload); try exclusion(payload)
            case "missing-payload": try fm.removeItem(at: payload)
            case "symlink": try fm.removeItem(at: payload); try fm.createSymbolicLink(at: payload, withDestinationURL: outside)
            case "hardlink": try fm.removeItem(at: payload); XCTAssertEqual(link(outside.path, payload.path), 0)
            default: XCTFail("unknown alteration")
            }
            let before = try snapshot(directory)
            XCTAssertThrowsError(try instance.cleanupSyntheticStage(id: id), alteration)
            XCTAssertEqual(try snapshot(directory), before, alteration)
            XCTAssertEqual(try Data(contentsOf: outside), outsideBytes, alteration)
        }
    }

    func testCleanupInterruptionLeavesDetectablePreservedResidue() throws {
        for failure in [SyntheticCleanupFailure.afterFirstUnlink, .afterPayloadUnlink] {
            let root = try parent().appendingPathComponent("root", isDirectory: true)
            let instance = try store(root)
            try instance.createFreshRoot()
            let (id, directory) = try detachedStage(in: root)
            XCTAssertThrowsError(try instance.cleanupSyntheticStage(id: id, injecting: failure))
            let before = try snapshot(directory)
            XCTAssertFalse(before.isEmpty)
            XCTAssertThrowsError(try instance.cleanupSyntheticStage(id: id))
            XCTAssertEqual(try snapshot(directory), before)
        }
    }

    func testBackupResetAndProtectionFailurePreserveDetachedStage() throws {
        let container = try parent()
        let root = container.appendingPathComponent("root", isDirectory: true)
        let trigger = container.appendingPathComponent("deny")
        let instance = try ProtectedRecoveryStaging(syntheticRoot: root, protectionCheck: { _ in
            if FileManager.default.fileExists(atPath: trigger.path) { throw Denied() }
        })
        try instance.createFreshRoot()
        let (id, directory) = try detachedStage(in: root)
        let before = try snapshot(directory)
        _ = try root.resourceValues(forKeys: [.isExcludedFromBackupKey])
        try exclusion(URL(fileURLWithPath: root.path, isDirectory: true), false)
        XCTAssertEqual(try URL(fileURLWithPath: root.path, isDirectory: true).resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup, false)
        XCTAssertThrowsError(try instance.cleanupSyntheticStage(id: id))
        XCTAssertEqual(try snapshot(directory), before)
        try exclusion(URL(fileURLWithPath: root.path, isDirectory: true))
        try Data().write(to: trigger)
        XCTAssertThrowsError(try instance.cleanupSyntheticStage(id: id))
        XCTAssertEqual(try snapshot(directory), before)
        try fm.removeItem(at: trigger)
        try instance.cleanupSyntheticStage(id: id)
        XCTAssertFalse(fm.fileExists(atPath: directory.path))
    }

    func testChildBackupResetWhenEffectiveFailsClosed() throws {
        let root = try parent().appendingPathComponent("root", isDirectory: true)
        let instance = try store(root)
        try instance.createFreshRoot()
        let (id, directory) = try detachedStage(in: root)
        let payload = directory.appendingPathComponent("fixture.bin")
        let before = try snapshot(directory)
        _ = try payload.resourceValues(forKeys: [.isExcludedFromBackupKey])
        try exclusion(URL(fileURLWithPath: payload.path), false)
        let value = try URL(fileURLWithPath: payload.path).resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup
        print("INDEPENDENT_CHILD_BACKUP_RESET_RESOURCE_VALUE \(String(describing: value))")
        guard value == false else { throw XCTSkip("The excluded parent makes the child resource value remain true here.") }
        XCTAssertThrowsError(try instance.cleanupSyntheticStage(id: id))
        XCTAssertEqual(try snapshot(directory), before)
    }

    func testUnexpectedRootEntriesAreNotDeletedOrAdopted() throws {
        let root = try parent().appendingPathComponent("root", isDirectory: true)
        let instance = try store(root)
        try instance.createFreshRoot()
        let unexpected = root.appendingPathComponent("unexpected")
        let bytes = Data("synthetic sentinel".utf8)
        try bytes.write(to: unexpected)
        let before = try snapshot(root)
        XCTAssertThrowsError(try instance.openExistingRoot())
        XCTAssertThrowsError(try instance.createSyntheticStage())
        XCTAssertEqual(try snapshot(root), before)
        XCTAssertEqual(try Data(contentsOf: unexpected), bytes)
    }

    func testSyntheticRootDoesNotTraverseSymlinkAndLockHardlinksFailClosed() throws {
        let container = try parent()
        let real = container.appendingPathComponent("real", isDirectory: true)
        try fm.createDirectory(at: real, withIntermediateDirectories: false)
        let linkURL = container.appendingPathComponent("linked", isDirectory: true)
        try fm.createSymbolicLink(at: linkURL, withDestinationURL: real)
        XCTAssertThrowsError(try store(linkURL.appendingPathComponent("root", isDirectory: true)))
        XCTAssertEqual(try fm.contentsOfDirectory(atPath: real.path), [])

        let root = container.appendingPathComponent("root", isDirectory: true)
        let instance = try store(root)
        try instance.createFreshRoot()
        let lock = root.appendingPathComponent(".root.lock")
        let outside = container.appendingPathComponent("outside")
        let bytes = Data("outside sentinel".utf8)
        try bytes.write(to: outside)
        try fm.removeItem(at: lock)
        XCTAssertEqual(link(outside.path, lock.path), 0)
        let before = try snapshot(root)
        XCTAssertThrowsError(try instance.openExistingRoot())
        XCTAssertEqual(try snapshot(root), before)
        XCTAssertEqual(try Data(contentsOf: outside), bytes)
    }

    func testSimulatorPlatformVerifierDoesNotInventProtection() throws {
        #if targetEnvironment(simulator)
        let root = try parent().appendingPathComponent("root", isDirectory: true)
        let instance = try ProtectedRecoveryStaging(syntheticRootWithPlatformVerifier: root)
        do {
            try instance.createFreshRoot()
            let attrs = try fm.attributesOfItem(atPath: root.path)
            XCTAssertEqual(attrs[.protectionKey] as? FileProtectionType, .complete)
        } catch {
            XCTAssertEqual(error as? RecoveryStagingError, .unavailable)
        }
        #else
        throw XCTSkip("Records observed simulator protection behavior only.")
        #endif
    }
}
#endif
