#if DEBUG
import DomainTypes
import Foundation
import Synchronization
import XCTest
@testable import ProtectedLocalStore

@MainActor
final class V3WorkspaceLifecycleTests: XCTestCase {
    private func fixture() throws -> (URL, URL, DeviceID) {
        let base = ProcessInfo.processInfo.environment["WL_P2_TEST_ROOT"].map { URL(fileURLWithPath: $0, isDirectory: true) } ?? FileManager.default.temporaryDirectory
        let parent = base.appendingPathComponent("v3-lifecycle-test-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: false)
        return (parent.appendingPathComponent("locator", isDirectory: true), parent.appendingPathComponent("workspace", isDirectory: true), DeviceID(rawValue: UUID())!)
    }
    private func lifecycle(_ root: URL, _ workspace: URL, _ device: DeviceID,
                           check: @escaping @Sendable (URL) throws -> Void = { _ in },
                           boundary: (@Sendable (V3WorkspaceLifecycleBoundary) -> Void)? = nil) throws -> V3WorkspaceLifecycle {
        try V3WorkspaceLifecycle(syntheticRoot: root, syntheticWorkspaceRoot: workspace, deviceID: device, protectionCheck: check, boundary: boundary)
    }
    private func mutation(_ identity: GuestWorkspaceIdentity) -> GuestLocalMutation {
        GuestLocalMutation(metadata: LocalCommandMetadata(workspaceID: identity.workspaceID, commandID: CommandID(rawValue: UUID())!,
                                                          deviceID: identity.deviceID, occurredAt: Instant(millisecondsSince1970: 1_700_000_000_000)!,
                                                          deliveryScope: .localOnly), recordID: RecordID(rawValue: UUID())!, payload: Data("synthetic".utf8))
    }
    func testStaleOrUnavailableInstallationLeavesCreationPathsUnused() throws {
        let (root, workspace, device) = try fixture()
        let otherDevice = try XCTUnwrap(DeviceID(rawValue: UUID()))
        let current = Mutex(Result<DeviceID, GuestIdentityError>.failure(.unavailable))
        let lifecycle = try V3WorkspaceLifecycle(
            syntheticRoot: root, syntheticWorkspaceRoot: workspace, deviceID: device, protectionCheck: { _ in },
            readInstallationDeviceID: { try current.withLock { try $0.get() } }
        )

        let failures: [(Result<DeviceID, GuestIdentityError>, V3WorkspaceLifecycleError)] = [
            (.failure(.unavailable), .unavailable),
            (.failure(.busy), .unavailable),
            (.success(otherDevice), .invalidState),
        ]
        for (identity, expected) in failures {
            current.withLock { $0 = identity }
            XCTAssertThrowsError(try lifecycle.createFreshWorkspace()) {
                XCTAssertEqual($0 as? V3WorkspaceLifecycleError, expected)
            }
            XCTAssertFalse(FileManager.default.fileExists(atPath: root.path))
            XCTAssertFalse(FileManager.default.fileExists(atPath: workspace.path))
        }

        current.withLock { $0 = .success(device) }
        let owner = try lifecycle.createFreshWorkspace()
        XCTAssertEqual(owner.identity.deviceID, device)
        XCTAssertTrue(FileManager.default.fileExists(atPath: root.appendingPathComponent("locator.active").path))
    }

    func testInstallationChangeAfterCreationMarkerPreservesInterruption() throws {
        let (root, workspace, device) = try fixture()
        let otherDevice = try XCTUnwrap(DeviceID(rawValue: UUID()))
        let current = Mutex(device)
        let lifecycle = try V3WorkspaceLifecycle(
            syntheticRoot: root, syntheticWorkspaceRoot: workspace, deviceID: device, protectionCheck: { _ in },
            boundary: { point in
                if point == .beforeWorkspaceCreation { current.withLock { $0 = otherDevice } }
            },
            readInstallationDeviceID: { current.withLock { $0 } }
        )
        XCTAssertThrowsError(try lifecycle.createFreshWorkspace()) {
            XCTAssertEqual($0 as? V3WorkspaceLifecycleError, .indeterminate)
        }
        let marker = root.appendingPathComponent("creation.started")
        let before = try Data(contentsOf: marker)
        XCTAssertFalse(FileManager.default.fileExists(atPath: workspace.path))
        XCTAssertFalse(FileManager.default.fileExists(atPath: root.appendingPathComponent("locator.active").path))

        current.withLock { $0 = device }
        XCTAssertThrowsError(try lifecycle.createFreshWorkspace()) {
            XCTAssertEqual($0 as? V3WorkspaceLifecycleError, .invalidState)
        }
        XCTAssertEqual(try Data(contentsOf: marker), before)
    }

    func testFreshCreationPublishesExactBindingAndPreservesLegacy() async throws {
        let (root, workspace, device) = try fixture()
        let legacy = root.deletingLastPathComponent().appendingPathComponent("GuestLocalRepositoryV2", isDirectory: true)
        try FileManager.default.createDirectory(at: legacy, withIntermediateDirectories: false)
        let sentinel = legacy.appendingPathComponent("legacy"); let original = Data("preserve".utf8)
        XCTAssertTrue(FileManager.default.createFile(atPath: sentinel.path, contents: original))
        let life = try lifecycle(root, workspace, device)
        let actor = try life.createFreshWorkspace()
        XCTAssertEqual(actor.identity.deviceID, device)
        let command = mutation(actor.identity); let result = try await actor.apply(command)
        XCTAssertEqual(result.status, .applied)
        let active = try Data(contentsOf: root.appendingPathComponent("locator.active"))
        let text = try XCTUnwrap(String(data: active, encoding: .utf8))
        XCTAssertTrue(text.contains(actor.identity.workspaceID.rawValue.uuidString.lowercased()))
        XCTAssertTrue(text.contains(device.rawValue.uuidString.lowercased()))
        XCTAssertEqual(try Data(contentsOf: sentinel), original)
        XCTAssertThrowsError(try life.openExistingWorkspace()) { XCTAssertEqual($0 as? V3WorkspaceLifecycleError, .busy) }
        XCTAssertThrowsError(try life.createFreshWorkspace())
    }
    func testAbsentLocatorAndOrphanNeverCreateOrAdopt() throws {
        let (root, workspace, device) = try fixture(); let life = try lifecycle(root, workspace, device)
        XCTAssertThrowsError(try life.openExistingWorkspace())
        XCTAssertFalse(FileManager.default.fileExists(atPath: root.path))
        XCTAssertFalse(FileManager.default.fileExists(atPath: workspace.path))
        try FileManager.default.createDirectory(at: workspace, withIntermediateDirectories: false)
        let sentinel = workspace.appendingPathComponent("unknown"); let data = Data("orphan".utf8)
        XCTAssertTrue(FileManager.default.createFile(atPath: sentinel.path, contents: data))
        XCTAssertThrowsError(try life.createFreshWorkspace()) { XCTAssertEqual($0 as? V3WorkspaceLifecycleError, .invalidState) }
        XCTAssertEqual(try Data(contentsOf: sentinel), data)
        XCTAssertFalse(FileManager.default.fileExists(atPath: root.path))
    }
    func testInterruptedCreationLeavesNoAutomaticReplacement() throws {
        let points: [V3WorkspaceLifecycleBoundary] = [.afterDirectory, .afterLock, .beforeStartedCreation, .afterStartedWrite,
            .afterStartedSync, .beforeWorkspaceCreation, .afterWorkspaceCreation, .afterLocatorCreation, .afterLocatorWrite,
            .afterLocatorSync, .afterRename, .afterDirectorySync]
        for point in points {
            let (root, workspace, device) = try fixture(); let life = try lifecycle(root, workspace, device)
            XCTAssertThrowsError(try life.createFreshWorkspace(injecting: point)) {
                XCTAssertEqual($0 as? V3WorkspaceLifecycleError, .indeterminate)
            }
            let before = try Set(FileManager.default.contentsOfDirectory(atPath: root.path))
            XCTAssertThrowsError(try life.openExistingWorkspace())
            XCTAssertThrowsError(try life.createFreshWorkspace())
            XCTAssertEqual(try Set(FileManager.default.contentsOfDirectory(atPath: root.path)), before)
            if point == .afterWorkspaceCreation || point == .afterLocatorCreation || point == .afterLocatorWrite || point == .afterLocatorSync {
                XCTAssertTrue(FileManager.default.fileExists(atPath: workspace.path))
                XCTAssertFalse(before.contains("locator.active"))
            }
        }
    }
    func testLocatorProtectedBeforeContentAndProtectionFailureIsPreserved() throws {
        let (root, workspace, device) = try fixture(); let observed = Mutex(false)
        let life = try lifecycle(root, workspace, device, boundary: { point in
            guard point == .afterLocatorCreation else { return }
            let path = root.appendingPathComponent("locator.pending")
            var fresh = URL(fileURLWithPath: path.path); fresh.removeCachedResourceValue(forKey: .isExcludedFromBackupKey)
            let size = try? FileManager.default.attributesOfItem(atPath: path.path)[.size] as? NSNumber
            let excluded = try? fresh.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup
            observed.withLock { $0 = size?.intValue == 0 && excluded == true }
        })
        _ = try life.createFreshWorkspace()
        XCTAssertTrue(observed.withLock { $0 })
        let (root2, workspace2, device2) = try fixture()
        let failing = try lifecycle(root2, workspace2, device2, check: { url in
            if url.lastPathComponent == "locator.pending" { throw V3WorkspaceLifecycleError.unavailable }
        })
        XCTAssertThrowsError(try failing.createFreshWorkspace()) { XCTAssertEqual($0 as? V3WorkspaceLifecycleError, .indeterminate) }
        XCTAssertTrue(FileManager.default.fileExists(atPath: workspace2.path))
        XCTAssertTrue(FileManager.default.fileExists(atPath: root2.appendingPathComponent("locator.pending").path))
        let observer = try lifecycle(root2, workspace2, device2)
        XCTAssertThrowsError(try observer.openExistingWorkspace()) { XCTAssertEqual($0 as? V3WorkspaceLifecycleError, .uncertain) }
    }
    func testMismatchedOrMalformedBindingIsRejected() throws {
        let (root, workspace, device) = try fixture(); let life = try lifecycle(root, workspace, device)
        let actor = try life.createFreshWorkspace()
        let wrongDevice = DeviceID(rawValue: UUID())!
        XCTAssertThrowsError(try lifecycle(root, workspace, wrongDevice).openExistingWorkspace()) {
            XCTAssertEqual($0 as? V3WorkspaceLifecycleError, .invalidState)
        }
        let file = root.appendingPathComponent("locator.active")
        let original = try Data(contentsOf: file)
        let fd = Darwin.open(file.path, O_WRONLY | O_TRUNC | O_NOFOLLOW)
        guard fd >= 0 else { throw V3WorkspaceLifecycleError.unavailable }
        let bad = Data("malformed".utf8)
        XCTAssertEqual(bad.withUnsafeBytes { Darwin.write(fd, $0.baseAddress, $0.count) }, bad.count)
        XCTAssertEqual(Darwin.close(fd), 0)
        XCTAssertThrowsError(try life.openExistingWorkspace())
        XCTAssertEqual(try Data(contentsOf: file), bad)
        XCTAssertNotEqual(original, bad)
        XCTAssertEqual(actor.identity.deviceID, device)
    }
}
#endif
