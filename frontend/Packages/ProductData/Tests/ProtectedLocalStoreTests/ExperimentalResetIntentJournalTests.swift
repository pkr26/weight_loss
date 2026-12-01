#if DEBUG
import Darwin
import DomainTypes
import Foundation
import Synchronization
import XCTest
@testable import ProtectedLocalStore

@MainActor
final class ExperimentalResetIntentJournalTests: XCTestCase {
    private func fixture(liveOwner: Bool = false) throws -> (URL, URL, GuestWorkspaceIdentity) {
        let base = ProcessInfo.processInfo.environment["WL_P2_TEST_ROOT"].map { URL(fileURLWithPath: $0, isDirectory: true) } ?? FileManager.default.temporaryDirectory
        let parent = base.appendingPathComponent("reset-intent-test-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: false)
        let identity = GuestWorkspaceIdentity(workspaceID: WorkspaceID(rawValue: UUID())!, deviceID: DeviceID(rawValue: UUID())!)
        let repo = parent.appendingPathComponent("repository", isDirectory: true)
        if liveOwner {
            _ = try GuestLocalRepository(syntheticDirectory: repo, identity: identity, mode: .createFresh, protectionCheck: { _ in })
        } else {
            try FileManager.default.createDirectory(at: repo, withIntermediateDirectories: false)
            var values = URLResourceValues(); values.isExcludedFromBackup = true
            var folder = repo; try folder.setResourceValues(values)
            let files: [(String, Data)] = [(".guest-repository.lock", Data()), ("repository.version", RepositoryStorage.marker(identity)), ("GuestRepository.sqlite", Data("synthetic".utf8))]
            for (name, data) in files {
                var file = repo.appendingPathComponent(name)
                XCTAssertTrue(FileManager.default.createFile(atPath: file.path, contents: data))
                try file.setResourceValues(values)
            }
        }
        return (parent.appendingPathComponent("journal", isDirectory: true), repo, identity)
    }
    private func journal(_ path: URL, _ repo: URL, _ identity: GuestWorkspaceIdentity,
                         check: @escaping @Sendable (URL) throws -> Void = { _ in },
                         boundary: (@Sendable (ExperimentalResetIntentFailure) -> Void)? = nil) throws -> ExperimentalResetIntentJournal {
        try ExperimentalResetIntentJournal(syntheticDirectory: path, syntheticRepository: repo, identity: identity, protectionCheck: check, boundary: boundary)
    }
    func testCreateRecordReplayConflictAndIdentity() throws {
        let (path, repo, identity) = try fixture()
        let store = try journal(path, repo, identity); try store.createFresh()
        XCTAssertEqual(try store.inspect(), .notRecorded)
        let id = UUID()
        XCTAssertEqual(try store.recordIntent(operationID: id), .recorded)
        XCTAssertEqual(try store.inspect(), .recorded(operationID: id))
        XCTAssertEqual(try store.recordIntent(operationID: id), .alreadyRecorded)
        XCTAssertThrowsError(try store.recordIntent(operationID: UUID())) { XCTAssertEqual($0 as? ExperimentalResetIntentError, .conflictingOperation) }
        let wrong = GuestWorkspaceIdentity(workspaceID: WorkspaceID(rawValue: UUID())!, deviceID: identity.deviceID)
        XCTAssertThrowsError(try journal(path, repo, wrong).inspect())
        XCTAssertEqual(try store.inspect(), .recorded(operationID: id))
    }
    func testMissingAndInterruptedInitializationNeverAdopted() throws {
        let (missing, repo, identity) = try fixture()
        let uninitialized = try journal(missing, repo, identity)
        XCTAssertThrowsError(try uninitialized.inspect())
        XCTAssertThrowsError(try uninitialized.recordIntent(operationID: UUID()))
        XCTAssertFalse(FileManager.default.fileExists(atPath: missing.path))
        for failure in [ExperimentalResetIntentFailure.afterDirectory, .afterLock, .afterReady, .afterInitialDirectorySync] {
            let (path, source, owner) = try fixture(); let item = try journal(path, source, owner)
            XCTAssertThrowsError(try item.createFresh(injecting: failure))
            XCTAssertThrowsError(try item.createFresh())
            switch failure {
            case .afterReady, .afterInitialDirectorySync:
                // An indeterminate setup may be visible; this is not proof of durability.
                XCTAssertEqual(try item.inspect(), .notRecorded)
            default: XCTAssertThrowsError(try item.inspect())
            }
        }
    }
    func testPendingAndCommittedFailureBoundariesFailClosedOrReload() throws {
        for failure in [ExperimentalResetIntentFailure.afterPendingCreation, .afterPendingWrite, .afterPendingSync, .afterRename, .afterDirectorySync] {
            let (path, repo, identity) = try fixture(); let item = try journal(path, repo, identity); try item.createFresh()
            let operation = UUID()
            XCTAssertThrowsError(try item.recordIntent(operationID: operation, injecting: failure)) {
                XCTAssertEqual($0 as? ExperimentalResetIntentError, .indeterminate)
            }
            switch failure {
            case .afterRename, .afterDirectorySync:
                XCTAssertEqual(try item.inspect(), .recorded(operationID: operation))
                XCTAssertEqual(try item.recordIntent(operationID: operation), .alreadyRecorded)
            default:
                XCTAssertThrowsError(try item.inspect()) { XCTAssertEqual($0 as? ExperimentalResetIntentError, .uncertain) }
                let before = try Data(contentsOf: path.appendingPathComponent("intent.pending"))
                XCTAssertThrowsError(try item.recordIntent(operationID: operation))
                XCTAssertEqual(try Data(contentsOf: path.appendingPathComponent("intent.pending")), before)
            }
        }
    }
    func testLiveRepositoryOwnerPreventsRecording() throws {
        let (path, repo, identity) = try fixture(liveOwner: true)
        let item = try journal(path, repo, identity); try item.createFresh()
        XCTAssertThrowsError(try item.recordIntent(operationID: UUID())) { XCTAssertEqual($0 as? ExperimentalResetIntentError, .busy) }
        XCTAssertEqual(try item.inspect(), .notRecorded)
    }
    func testPendingProtectionBeforeWriteAndFailurePreservation() throws {
        let (path, repo, identity) = try fixture(); let observed = Mutex(false)
        let item = try journal(path, repo, identity, boundary: { point in
            if point == .afterPendingCreation {
                let pending = path.appendingPathComponent("intent.pending")
                var fresh = URL(fileURLWithPath: pending.path); fresh.removeCachedResourceValue(forKey: .isExcludedFromBackupKey)
                let size = try? FileManager.default.attributesOfItem(atPath: pending.path)[.size] as? NSNumber
                let excluded = try? fresh.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup
                observed.withLock { $0 = size?.intValue == 0 && excluded == true }
            }
        })
        try item.createFresh()
        XCTAssertEqual(try item.recordIntent(operationID: UUID()), .recorded)
        XCTAssertTrue(observed.withLock { $0 })
        let (path2, repo2, identity2) = try fixture()
        let failing = try journal(path2, repo2, identity2, check: { url in
            if url.lastPathComponent == "intent.pending" { throw ExperimentalResetIntentError.unavailable }
        })
        try failing.createFresh()
        XCTAssertThrowsError(try failing.recordIntent(operationID: UUID())) { XCTAssertEqual($0 as? ExperimentalResetIntentError, .indeterminate) }
        let observer = try journal(path2, repo2, identity2)
        XCTAssertThrowsError(try observer.inspect()) { XCTAssertEqual($0 as? ExperimentalResetIntentError, .uncertain) }
        XCTAssertTrue(FileManager.default.fileExists(atPath: path2.appendingPathComponent("intent.pending").path))
    }
    func testNonV4UnknownAndHardlinkedStateRejected() throws {
        let (path, repo, identity) = try fixture(); let item = try journal(path, repo, identity); try item.createFresh()
        let invalid = UUID(uuidString: "00000000-0000-0000-0000-000000000000")!
        XCTAssertThrowsError(try item.recordIntent(operationID: invalid)) { XCTAssertEqual($0 as? ExperimentalResetIntentError, .invalidState) }
        XCTAssertEqual(try item.inspect(), .notRecorded)
        let unknown = path.appendingPathComponent("unknown")
        XCTAssertTrue(FileManager.default.createFile(atPath: unknown.path, contents: Data("keep".utf8)))
        XCTAssertThrowsError(try item.inspect())
        XCTAssertEqual(try Data(contentsOf: unknown), Data("keep".utf8))
        let (path2, repo2, identity2) = try fixture(); let second = try journal(path2, repo2, identity2); try second.createFresh()
        let ready = path2.appendingPathComponent("ready.version"), hardlink = path2.deletingLastPathComponent().appendingPathComponent("hardlink")
        try FileManager.default.linkItem(at: ready, to: hardlink)
        XCTAssertThrowsError(try second.inspect())
        XCTAssertEqual(try Data(contentsOf: ready), try Data(contentsOf: hardlink))
    }
    func testInvalidPersistedOperationAndSymlinkPreserveBytes() throws {
        let (path, repo, identity) = try fixture(); let item = try journal(path, repo, identity); try item.createFresh()
        XCTAssertEqual(try item.recordIntent(operationID: UUID()), .recorded)
        let active = path.appendingPathComponent("intent.active")
        let invalid = "experimental-reset-intent-operation:1\nworkspace:\(identity.workspaceID.rawValue.uuidString.lowercased())\ndevice:\(identity.deviceID.rawValue.uuidString.lowercased())\noperation:00000000-0000-0000-0000-000000000000\n"
        let fd = Darwin.open(active.path, O_WRONLY | O_TRUNC | O_NOFOLLOW)
        guard fd >= 0 else { throw ExperimentalResetIntentError.unavailable }
        let bytes = Data(invalid.utf8)
        XCTAssertEqual(bytes.withUnsafeBytes { Darwin.write(fd, $0.baseAddress, $0.count) }, bytes.count)
        XCTAssertEqual(Darwin.close(fd), 0)
        XCTAssertThrowsError(try item.inspect()) { XCTAssertEqual($0 as? ExperimentalResetIntentError, .invalidState) }
        XCTAssertEqual(try Data(contentsOf: active), bytes)

        let (path2, repo2, identity2) = try fixture(); let other = try journal(path2, repo2, identity2); try other.createFresh()
        let marker = path2.appendingPathComponent("ready.version"), saved = path2.deletingLastPathComponent().appendingPathComponent("saved-marker")
        try FileManager.default.moveItem(at: marker, to: saved)
        try FileManager.default.createSymbolicLink(at: marker, withDestinationURL: saved)
        let savedBytes = try Data(contentsOf: saved)
        XCTAssertThrowsError(try other.inspect())
        XCTAssertEqual(try Data(contentsOf: saved), savedBytes)
    }
}
#endif
