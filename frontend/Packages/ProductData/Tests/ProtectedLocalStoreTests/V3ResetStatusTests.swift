#if DEBUG
import Darwin
import DomainTypes
import Foundation
import Synchronization
import XCTest
@testable import ProtectedLocalStore

@MainActor
final class V3ResetStatusTests: XCTestCase {
    private struct Fixture {
        let locator: URL; let workspace: URL; let store: URL; let device: DeviceID; let workspaceID: WorkspaceID
        let operation: UUID
    }
    private func fixture(active: Bool = false, pending: Bool = false) throws -> Fixture {
        let base = ProcessInfo.processInfo.environment["WL_P2_TEST_ROOT"].map { URL(fileURLWithPath: $0, isDirectory: true) } ?? FileManager.default.temporaryDirectory
        let parent = base.appendingPathComponent("v3-status-test-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: false)
        let locator = parent.appendingPathComponent("locator", isDirectory: true)
        let workspace = parent.appendingPathComponent("workspace", isDirectory: true)
        let storage = workspace.appendingPathComponent("storage", isDirectory: true)
        let store = storage.appendingPathComponent("store", isDirectory: true)
        let preflight = storage.appendingPathComponent("GuestRepositoryPreflightV2", isDirectory: true)
        var values = URLResourceValues(); values.isExcludedFromBackup = true
        for var directory in [locator, workspace, storage, store, preflight] {
            try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: false)
            try directory.setResourceValues(values)
        }
        let device = DeviceID(rawValue: UUID())!, id = WorkspaceID(rawValue: UUID())!, creation = UUID(), operation = UUID()
        let identity = GuestWorkspaceIdentity(workspaceID: id, deviceID: device)
        let start = "v3-locator-creation:1\ndevice:\(device.rawValue.uuidString.lowercased())\noperation:\(creation.uuidString.lowercased())\n"
        let bound = "v3-workspace-locator:1\nworkspace:\(id.rawValue.uuidString.lowercased())\ndevice:\(device.rawValue.uuidString.lowercased())\ncreation:\(creation.uuidString.lowercased())\n"
        let ready = "fenced-guest-workspace:3\nworkspace:\(id.rawValue.uuidString.lowercased())\ndevice:\(device.rawValue.uuidString.lowercased())\n"
        let reset = "fenced-guest-reset-intent:1\nworkspace:\(id.rawValue.uuidString.lowercased())\ndevice:\(device.rawValue.uuidString.lowercased())\noperation:\(operation.uuidString.lowercased())\n"
        var files: [(URL, Data)] = [(locator.appendingPathComponent(".locator.lock"), Data()),
                                    (locator.appendingPathComponent("creation.started"), Data(start.utf8)),
                                    (locator.appendingPathComponent("locator.active"), Data(bound.utf8)),
                                    (workspace.appendingPathComponent(".owner.lock"), Data()),
                                    (workspace.appendingPathComponent("workspace.version"), Data(ready.utf8)),
                                    (store.appendingPathComponent(".guest-repository.lock"), Data()),
                                    (store.appendingPathComponent("repository.version"), RepositoryStorage.marker(identity)),
                                    (store.appendingPathComponent("GuestRepository.sqlite"), Data("synthetic db bytes".utf8)),
                                    (store.appendingPathComponent("GuestRepository.sqlite-wal"), Data("synthetic wal".utf8)),
                                    (store.appendingPathComponent("GuestRepository.sqlite-shm"), Data("synthetic shm".utf8)),
                                    (preflight.appendingPathComponent("preserve-unknown"), Data("retained".utf8))]
        if active { files.append((workspace.appendingPathComponent("reset.active"), Data(reset.utf8))) }
        if pending { files.append((workspace.appendingPathComponent("reset.pending"), Data("partial".utf8))) }
        for (url, data) in files {
            XCTAssertTrue(FileManager.default.createFile(atPath: url.path, contents: data))
            var item = url; try item.setResourceValues(values)
        }
        return Fixture(locator: locator, workspace: workspace, store: store, device: device, workspaceID: id, operation: operation)
    }
    private func lifecycle(_ f: Fixture, check: @escaping @Sendable (URL) throws -> Void = { _ in },
                           boundary: (@Sendable (V3ResetStatusBoundary) -> Void)? = nil) throws -> V3WorkspaceLifecycle {
        try V3WorkspaceLifecycle(syntheticRoot: f.locator, syntheticWorkspaceRoot: f.workspace,
                                 deviceID: f.device, protectionCheck: check, statusBoundary: boundary)
    }
    private func contents(_ f: Fixture) throws -> [String: Data] {
        var result: [String: Data] = [:]
        for (prefix, root) in [("locator", f.locator), ("workspace", f.workspace)] {
            guard let iterator = FileManager.default.enumerator(at: root, includingPropertiesForKeys: [.isRegularFileKey]) else { throw V3WorkspaceLifecycleError.unavailable }
            for case let url as URL in iterator {
                if try url.resourceValues(forKeys: [.isRegularFileKey]).isRegularFile == true {
                    result[prefix + String(url.path.dropFirst(root.path.count))] = try Data(contentsOf: url)
                }
            }
        }
        return result
    }
    func testStatusReportsThreeLocalStatesWithoutChangingAnyFiles() throws {
        for (active, pending, expected): (Bool, Bool, V3ResetIntentStatus?) in [(false, false, .noIntentMarkerObserved), (true, false, nil), (false, true, .pendingNeedsReview)] {
            let f = try fixture(active: active, pending: pending); let life = try lifecycle(f)
            let before = try contents(f)
            let status = try life.inspectResetIntent()
            XCTAssertEqual(status, expected ?? .recorded(operationID: f.operation))
            XCTAssertEqual(try contents(f), before)
        }
    }
    func testOwnerAndRepositoryContentionAreBusyAndReleased() throws {
        let f = try fixture(); let life = try lifecycle(f)
        for path in [f.workspace.appendingPathComponent(".owner.lock"), f.store.appendingPathComponent(".guest-repository.lock")] {
            let fd = Darwin.open(path.path, O_RDWR | O_NOFOLLOW); XCTAssertGreaterThanOrEqual(fd, 0)
            XCTAssertEqual(flock(fd, LOCK_EX | LOCK_NB), 0)
            XCTAssertThrowsError(try life.inspectResetIntent()) { XCTAssertEqual($0 as? V3WorkspaceLifecycleError, .busy) }
            XCTAssertEqual(flock(fd, LOCK_UN), 0); XCTAssertEqual(Darwin.close(fd), 0)
            XCTAssertEqual(try life.inspectResetIntent(), .noIntentMarkerObserved)
        }
    }
    func testHooksRunWithLocksHeld() throws {
        let f = try fixture(); let observations = Mutex<[V3ResetStatusBoundary]>([])
        let life = try lifecycle(f, boundary: { point in
            let paths: [URL]
            switch point {
            case .afterLocatorLock: paths = [f.locator.appendingPathComponent(".locator.lock")]
            case .afterOwnerLock: paths = [f.locator.appendingPathComponent(".locator.lock"), f.workspace.appendingPathComponent(".owner.lock")]
            case .afterRepositoryLock: paths = [f.locator.appendingPathComponent(".locator.lock"), f.workspace.appendingPathComponent(".owner.lock"), f.store.appendingPathComponent(".guest-repository.lock")]
            }
            let allBusy = paths.allSatisfy { path in
                let fd = Darwin.open(path.path, O_RDWR | O_NOFOLLOW); guard fd >= 0 else { return false }
                defer { _ = Darwin.close(fd) }
                if flock(fd, LOCK_EX | LOCK_NB) == 0 { _ = flock(fd, LOCK_UN); return false }
                return true
            }
            if allBusy { observations.withLock { $0.append(point) } }
        })
        XCTAssertEqual(try life.inspectResetIntent(), .noIntentMarkerObserved)
        XCTAssertEqual(observations.withLock { $0.count }, 3)
    }
    func testUnknownAndCorruptStatesNeverBecomeSafeStatus() throws {
        let f = try fixture(active: true, pending: true); let life = try lifecycle(f)
        let before = try contents(f)
        XCTAssertThrowsError(try life.inspectResetIntent())
        XCTAssertEqual(try contents(f), before)
        let f2 = try fixture(active: true); let life2 = try lifecycle(f2)
        let unknown = f2.store.appendingPathComponent("unknown")
        XCTAssertTrue(FileManager.default.createFile(atPath: unknown.path, contents: Data("keep".utf8)))
        XCTAssertThrowsError(try life2.inspectResetIntent())
        XCTAssertEqual(try Data(contentsOf: unknown), Data("keep".utf8))
        let f3 = try fixture(active: true); let bad = try lifecycle(f3, check: { url in
            if url.lastPathComponent == "reset.active" { throw V3WorkspaceLifecycleError.unavailable }
        })
        XCTAssertThrowsError(try bad.inspectResetIntent())
        XCTAssertTrue(FileManager.default.fileExists(atPath: f3.workspace.appendingPathComponent("reset.active").path))
    }
    func testLiveWorkspaceOwnerPreventsStatus() throws {
        let f = try fixture()
        let root = f.workspace.deletingLastPathComponent().appendingPathComponent("live-workspace")
        let actor = try FencedGuestRepositoryV3(syntheticRoot: root, mode: .createFreshWorkspace(deviceID: f.device), protectionCheck: { _ in })
        XCTAssertThrowsError(try FencedGuestRepositoryV3.inspectLocalReset(root: root, identity: actor.identity, protection: .synthetic({ _ in }), signal: { _ in })) {
            XCTAssertEqual($0 as? FencedGuestRepositoryError, .busy)
        }
    }
}
#endif
