#if DEBUG
import DomainTypes
import Foundation
import Synchronization
import XCTest
@testable import ProtectedLocalStore

@MainActor
final class FencedGuestRepositoryV3Tests: XCTestCase {
    private func fixture() throws -> (URL, DeviceID) {
        let base = ProcessInfo.processInfo.environment["WL_P2_TEST_ROOT"].map { URL(fileURLWithPath: $0, isDirectory: true) } ?? FileManager.default.temporaryDirectory
        let parent = base.appendingPathComponent("fenced-v3-test-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: false)
        return (parent.appendingPathComponent("v3", isDirectory: true), DeviceID(rawValue: UUID())!)
    }
    private func create(_ root: URL, _ device: DeviceID,
                        barrier: (@Sendable (FencedGuestOperationBoundary) async -> Void)? = nil) throws -> FencedGuestRepositoryV3 {
        try FencedGuestRepositoryV3(syntheticRoot: root, mode: .createFreshWorkspace(deviceID: device), protectionCheck: { _ in }, barrier: barrier)
    }
    private func mutation(_ identity: GuestWorkspaceIdentity, record: RecordID = RecordID(rawValue: UUID())!,
                          payload: Data = Data("synthetic".utf8)) -> GuestLocalMutation {
        GuestLocalMutation(metadata: LocalCommandMetadata(workspaceID: identity.workspaceID, commandID: CommandID(rawValue: UUID())!,
                                                          deviceID: identity.deviceID, occurredAt: Instant(millisecondsSince1970: 1_700_000_000_000)!,
                                                          deliveryScope: .localOnly), recordID: record, payload: payload)
    }
    func testSnapshotReturnsOnlyCurrentRecordsAndReplayPreservesRevision() async throws {
        let (root, device) = try fixture()
        let owner = try create(root, device)
        let empty = try await owner.readSnapshot()
        XCTAssertEqual(empty.workspaceID, owner.identity.workspaceID)
        XCTAssertNil(empty.revision)
        XCTAssertTrue(empty.records.isEmpty)

        let first = mutation(owner.identity)
        let second = mutation(owner.identity)
        _ = try await owner.apply(first)
        _ = try await owner.apply(second)
        let revised = mutation(owner.identity, record: first.recordID, payload: Data("revised".utf8))
        _ = try await owner.apply(revised)
        let snapshot = try await owner.readSnapshot()
        XCTAssertEqual(snapshot.revision, 3)
        XCTAssertEqual(snapshot.records.map(\.recordID), [second.recordID, first.recordID])
        XCTAssertEqual(snapshot.records.map(\.revision), [2, 3])
        XCTAssertEqual(snapshot.records.map(\.payload), [second.payload, revised.payload])
        let replay = try await owner.apply(first)
        XCTAssertEqual(replay.status, .alreadyApplied)
        let afterReplay = try await owner.readSnapshot()
        XCTAssertEqual(afterReplay, snapshot)

        try await owner.recordResetIntent(operationID: UUID())
        do { _ = try await owner.readSnapshot(); XCTFail("A fenced workspace returned a snapshot.") }
        catch { XCTAssertEqual(error as? FencedGuestRepositoryError, .fenced) }
    }

    func testSnapshotRejectsOwnerChangesAfterReading() async throws {
        let (root, device) = try fixture()
        let unexpected = root.appendingPathComponent("unexpected-synthetic-file")
        let owner = try create(root, device, barrier: { point in
            if point == .afterRead { try? Data("synthetic".utf8).write(to: unexpected) }
        })
        _ = try await owner.apply(mutation(owner.identity))
        do { _ = try await owner.readSnapshot(); XCTFail("The snapshot escaped the post-read owner check.") }
        catch { XCTAssertEqual(error as? FencedGuestRepositoryError, .unavailable) }
        XCTAssertEqual(try Data(contentsOf: unexpected), Data("synthetic".utf8))
    }

    func testFreshWorkspaceReadWriteAndFenceNeverTouchV2() async throws {
        let (root, device) = try fixture()
        let legacy = root.deletingLastPathComponent().appendingPathComponent("GuestLocalRepositoryV2", isDirectory: true)
        try FileManager.default.createDirectory(at: legacy, withIntermediateDirectories: false)
        let sentinel = legacy.appendingPathComponent("do-not-adopt")
        let original = Data("legacy bytes".utf8); XCTAssertTrue(FileManager.default.createFile(atPath: sentinel.path, contents: original))
        let actor = try create(root, device)
        XCTAssertEqual(actor.identity.deviceID, device)
        let command = mutation(actor.identity)
        let applied = try await actor.apply(command); XCTAssertEqual(applied.status, .applied)
        let current = try await actor.read(command.recordID); XCTAssertEqual(current?.payload, command.payload)
        let replay = try await actor.apply(command); XCTAssertEqual(replay.status, .alreadyApplied)
        try await actor.recordResetIntent(operationID: UUID())
        do { _ = try await actor.read(command.recordID); XCTFail() }
        catch { XCTAssertEqual(error as? FencedGuestRepositoryError, .fenced) }
        do { _ = try await actor.apply(mutation(actor.identity)); XCTFail() }
        catch { XCTAssertEqual(error as? FencedGuestRepositoryError, .fenced) }
        XCTAssertEqual(try Data(contentsOf: sentinel), original)
        XCTAssertThrowsError(try FencedGuestRepositoryV3(syntheticRoot: root,
            mode: .openExistingWorkspace(workspaceID: actor.identity.workspaceID, deviceID: device), protectionCheck: { _ in })) {
            XCTAssertEqual($0 as? FencedGuestRepositoryError, .busy)
        }
    }
    func testMissingAndUnknownRootsFailClosedWithoutAdoption() async throws {
        let (root, device) = try fixture()
        let workspace = WorkspaceID(rawValue: UUID())!
        XCTAssertThrowsError(try FencedGuestRepositoryV3(syntheticRoot: root,
            mode: .openExistingWorkspace(workspaceID: workspace, deviceID: device), protectionCheck: { _ in }))
        XCTAssertFalse(FileManager.default.fileExists(atPath: root.path))
        let actor = try create(root, device)
        let unknown = root.appendingPathComponent("unknown")
        XCTAssertTrue(FileManager.default.createFile(atPath: unknown.path, contents: Data("preserve".utf8)))
        do { _ = try await actor.read(RecordID(rawValue: UUID())!); XCTFail() }
        catch { XCTAssertNotNil(error as? FencedGuestRepositoryError) }
        XCTAssertEqual(try Data(contentsOf: unknown), Data("preserve".utf8))
    }
    func testIntentFailureBoundariesBlockOwnerAndPreserveExistingData() async throws {
        for point in [FencedGuestIntentBoundary.afterPendingCreation, .afterPendingWrite, .afterPendingSync, .afterRename, .afterDirectorySync] {
            let (root, device) = try fixture(); let actor = try create(root, device)
            let command = mutation(actor.identity); _ = try await actor.apply(command)
            let db = root.appendingPathComponent("storage/store/GuestRepository.sqlite")
            let before = try Data(contentsOf: db)
            do { try await actor.recordResetIntent(operationID: UUID(), injecting: point); XCTFail() }
            catch { XCTAssertEqual(error as? FencedGuestRepositoryError, .indeterminate) }
            do { _ = try await actor.read(command.recordID); XCTFail() }
            catch { XCTAssertEqual(error as? FencedGuestRepositoryError, .unavailable) }
            XCTAssertEqual(try Data(contentsOf: db), before)
            let expected = (point == .afterRename || point == .afterDirectorySync) ? "reset.active" : "reset.pending"
            XCTAssertTrue(FileManager.default.fileExists(atPath: root.appendingPathComponent(expected).path))
        }
    }
    func testInvalidOperationDoesNotFence() async throws {
        let (root, device) = try fixture(); let actor = try create(root, device)
        let invalid = UUID(uuidString: "00000000-0000-0000-0000-000000000000")!
        do { try await actor.recordResetIntent(operationID: invalid); XCTFail() }
        catch { XCTAssertEqual(error as? FencedGuestRepositoryError, .invalidState) }
        let command = mutation(actor.identity)
        let result = try await actor.apply(command)
        XCTAssertEqual(result.status, .applied)
    }
    func testUnderlyingRollbackAndIndeterminateSaveStayDistinct() async throws {
        let (root, device) = try fixture(); let actor = try create(root, device)
        let command = mutation(actor.identity)
        do { _ = try await actor.apply(command, injecting: .beforeSave); XCTFail() }
        catch { XCTAssertEqual(error as? GuestRepositoryError, .unavailable) }
        let missing = try await actor.read(command.recordID); XCTAssertNil(missing)
        do { _ = try await actor.apply(command, injecting: .afterSave); XCTFail() }
        catch { XCTAssertEqual(error as? GuestRepositoryError, .indeterminate) }
        do { _ = try await actor.read(command.recordID); XCTFail() }
        catch { XCTAssertEqual(error as? GuestRepositoryError, .unavailable) }
    }
    func testIntentFileIsProtectedBeforeItsBytesAreWritten() async throws {
        let (root, device) = try fixture(); let observed = Mutex(false)
        let actor = try FencedGuestRepositoryV3(syntheticRoot: root, mode: .createFreshWorkspace(deviceID: device),
            protectionCheck: { _ in }, intentBoundary: { point in
                guard point == .afterPendingCreation else { return }
                let url = root.appendingPathComponent("reset.pending")
                var fresh = URL(fileURLWithPath: url.path); fresh.removeCachedResourceValue(forKey: .isExcludedFromBackupKey)
                let size = try? FileManager.default.attributesOfItem(atPath: url.path)[.size] as? NSNumber
                let excluded = try? fresh.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup
                observed.withLock { $0 = size?.intValue == 0 && excluded == true }
            })
        try await actor.recordResetIntent(operationID: UUID())
        XCTAssertTrue(observed.withLock { $0 })
    }
    func testResetCannotPassAnAwaitedOperation() async throws {
        for point in [FencedGuestOperationBoundary.beforeApply, .afterApply, .beforeRead, .afterRead] {
            let (root, device) = try fixture()
            let arrived = AsyncStream<Void>.makeStream(), release = AsyncStream<Void>.makeStream()
            let actor = try create(root, device, barrier: { boundary in
                guard boundary == point else { return }
                arrived.continuation.yield()
                var iterator = release.stream.makeAsyncIterator()
                _ = await iterator.next()
            })
            let command = mutation(actor.identity)
            let inFlight = Task {
                if point == .beforeRead || point == .afterRead { _ = try await actor.read(command.recordID) }
                else { _ = try await actor.apply(command) }
            }
            var arrivedIterator = arrived.stream.makeAsyncIterator()
            _ = await arrivedIterator.next()
            do { try await actor.recordResetIntent(operationID: UUID()); XCTFail() }
            catch { XCTAssertEqual(error as? FencedGuestRepositoryError, .busy) }
            release.continuation.yield(); _ = try await inFlight.value
            try await actor.recordResetIntent(operationID: UUID())
            do { _ = try await actor.apply(command); XCTFail() }
            catch { XCTAssertEqual(error as? FencedGuestRepositoryError, .fenced) }
            arrived.continuation.finish(); release.continuation.finish()
        }
    }
}
#endif
