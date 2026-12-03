#if DEBUG
import Darwin
import DomainTypes
import Foundation
import SQLite3
import Synchronization
import XCTest
@testable import ProtectedLocalStore

@MainActor
final class RecoveryAdmissionTests: XCTestCase {
    func testLockIdentityAcceptsChangeTimeDriftAndRejectsDifferentFiles() {
        var descriptor = stat()
        descriptor.st_dev = 1
        descriptor.st_ino = 2
        descriptor.st_mode = mode_t(S_IFREG) | 0o600
        descriptor.st_nlink = 1

        var path = descriptor
        path.st_ctimespec.tv_nsec = 100
        XCTAssertTrue(RecoveryAdmission.matchesLockFile(descriptor, path))

        path.st_ino = 3
        XCTAssertFalse(RecoveryAdmission.matchesLockFile(descriptor, path))
        path = descriptor
        path.st_dev = 4
        XCTAssertFalse(RecoveryAdmission.matchesLockFile(descriptor, path))
        path = descriptor
        path.st_mtimespec.tv_nsec = 10
        XCTAssertFalse(RecoveryAdmission.matchesLockFile(descriptor, path))

        var hardLink = descriptor
        hardLink.st_nlink = 2
        XCTAssertFalse(RecoveryAdmission.matchesLockFile(hardLink, hardLink))
        var symlink = descriptor
        symlink.st_mode = mode_t(S_IFLNK) | 0o600
        XCTAssertFalse(RecoveryAdmission.matchesLockFile(symlink, symlink))
    }

    private func fixture(populated: Bool = false) async throws -> (URL, URL, GuestWorkspaceIdentity) {
        let base = ProcessInfo.processInfo.environment["WL_P2_TEST_ROOT"].map { URL(fileURLWithPath: $0, isDirectory: true) } ?? FileManager.default.temporaryDirectory
        let parent = base.appendingPathComponent("admission-test-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: false)
        let identity = GuestWorkspaceIdentity(workspaceID: WorkspaceID(rawValue: UUID())!, deviceID: DeviceID(rawValue: UUID())!)
        let live = parent.appendingPathComponent("live", isDirectory: true)
        let repository = try GuestLocalRepository(syntheticDirectory: live, identity: identity, mode: .createFresh, protectionCheck: { _ in })
        if populated {
            let metadata = LocalCommandMetadata(workspaceID: identity.workspaceID, commandID: CommandID(rawValue: UUID())!,
                                                deviceID: identity.deviceID, occurredAt: Instant(millisecondsSince1970: 1_700_000_000_000)!,
                                                deliveryScope: .localOnly)
            _ = try await repository.apply(GuestLocalMutation(metadata: metadata, recordID: RecordID(rawValue: UUID())!, payload: Data("synthetic value".utf8)))
        }
        let source = parent.appendingPathComponent("source", isDirectory: true)
        try FileManager.default.createDirectory(at: source, withIntermediateDirectories: false)
        var values = URLResourceValues(); values.isExcludedFromBackup = true
        var excluded = source; try excluded.setResourceValues(values)
        for name in [".guest-repository.lock", "repository.version"] {
            try FileManager.default.copyItem(at: live.appendingPathComponent(name), to: source.appendingPathComponent(name))
            #if os(iOS)
            var file = source.appendingPathComponent(name); try file.setResourceValues(values)
            #endif
        }
        var input: OpaquePointer?, output: OpaquePointer?
        guard sqlite3_open_v2(live.appendingPathComponent("GuestRepository.sqlite").path, &input, SQLITE_OPEN_READONLY, nil) == SQLITE_OK,
              sqlite3_open_v2(source.appendingPathComponent("GuestRepository.sqlite").path, &output, SQLITE_OPEN_READWRITE | SQLITE_OPEN_CREATE, nil) == SQLITE_OK,
              let input, let output else { throw RecoveryAdmissionError.unavailable }
        guard let backup = sqlite3_backup_init(output, "main", input, "main"), sqlite3_backup_step(backup, -1) == SQLITE_DONE,
              sqlite3_backup_finish(backup) == SQLITE_OK, sqlite3_close(input) == SQLITE_OK, sqlite3_close(output) == SQLITE_OK else {
            throw RecoveryAdmissionError.unavailable
        }
        #if os(iOS)
        var db = source.appendingPathComponent("GuestRepository.sqlite"); try db.setResourceValues(values)
        #endif
        return (parent.appendingPathComponent("staging", isDirectory: true), source, identity)
    }
    private func admission(_ root: URL, _ source: URL, _ identity: GuestWorkspaceIdentity,
                           limits: RecoveryAdmissionLimits = .init(stages: 2, copiedBytes: 10_000_000),
                           check: @escaping @Sendable (URL) throws -> Void = { _ in },
                           before: (@Sendable (URL, URL) throws -> Void)? = nil,
                           diagnostic: (@Sendable (String) -> Void)? = nil) throws -> RecoveryAdmission {
        try RecoveryAdmission(syntheticRoot: root, syntheticSource: source, identity: identity,
                              purpose: .repositoryRecoveryCandidate, limits: limits, protectionCheck: check, beforeCopy: before, diagnostic: diagnostic)
    }
    private func replaceMarker(_ source: URL, identity: GuestWorkspaceIdentity) throws {
        let marker = Data("guest-local-repository:2\nworkspace:\(identity.workspaceID.rawValue.uuidString.lowercased())\ndevice:\(identity.deviceID.rawValue.uuidString.lowercased())\n".utf8)
        let fd = Darwin.open(source.appendingPathComponent("repository.version").path, O_WRONLY | O_TRUNC | O_NOFOLLOW)
        guard fd >= 0 else { throw RecoveryAdmissionError.unavailable }
        defer { _ = Darwin.close(fd) }
        let written = marker.withUnsafeBytes { Darwin.write(fd, $0.baseAddress, $0.count) }
        guard written == marker.count, fsync(fd) == 0 else { throw RecoveryAdmissionError.unavailable }
    }
    private func assertIncomplete(_ root: URL) throws {
        let stage = try XCTUnwrap(FileManager.default.contentsOfDirectory(atPath: root.path).first { $0.hasPrefix("stage-") })
        XCTAssertFalse(FileManager.default.fileExists(atPath: root.appendingPathComponent(stage).appendingPathComponent("complete.version").path))
    }
    func testPopulatedCandidatePassesSemanticValidation() async throws {
        let (root, source, identity) = try await fixture(populated: true)
        let before = try Data(contentsOf: source.appendingPathComponent("GuestRepository.sqlite"))
        let item = try admission(root, source, identity); try item.createFreshRoot()
        XCTAssertGreaterThan(try item.admit().copiedBytes, 0)
        XCTAssertEqual(try Data(contentsOf: source.appendingPathComponent("GuestRepository.sqlite")), before)
    }
    func testForgedWorkspaceAndDeviceMarkersAreRejected() async throws {
        for foreignWorkspace in [true, false] {
            let (root, source, owner) = try await fixture(populated: true)
            let claimed = GuestWorkspaceIdentity(workspaceID: foreignWorkspace ? WorkspaceID(rawValue: UUID())! : owner.workspaceID,
                                                 deviceID: DeviceID(rawValue: UUID())!)
            try replaceMarker(source, identity: claimed)
            let before = try Data(contentsOf: source.appendingPathComponent("GuestRepository.sqlite"))
            let phases = Mutex<[String]>([])
            let item = try admission(root, source, claimed, diagnostic: { phase in phases.withLock { $0.append(phase) } }); try item.createFreshRoot()
            XCTAssertThrowsError(try item.admit())
            XCTAssertTrue(phases.withLock { $0.contains("validation-semantic-invalid") })
            try assertIncomplete(root)
            XCTAssertEqual(try Data(contentsOf: source.appendingPathComponent("GuestRepository.sqlite")), before)
        }
    }
    func testInvalidRevisionClockIsRejected() async throws {
        let (root, source, identity) = try await fixture(populated: true)
        let database = source.appendingPathComponent("GuestRepository.sqlite")
        var db: OpaquePointer?
        guard sqlite3_open_v2(database.path, &db, SQLITE_OPEN_READWRITE, nil) == SQLITE_OK, let db else {
            throw RecoveryAdmissionError.unavailable
        }
        XCTAssertEqual(sqlite3_exec(db, "UPDATE ZREVISIONCLOCK SET ZVALUE = 0", nil, nil, nil), SQLITE_OK)
        XCTAssertEqual(sqlite3_close(db), SQLITE_OK)
        #if os(iOS)
        var values = URLResourceValues(); values.isExcludedFromBackup = true
        for name in ["GuestRepository.sqlite", "GuestRepository.sqlite-wal", "GuestRepository.sqlite-shm"] {
            var item = source.appendingPathComponent(name)
            if FileManager.default.fileExists(atPath: item.path) { try item.setResourceValues(values) }
        }
        #endif
        let before = try Data(contentsOf: database)
        let phases = Mutex<[String]>([])
        let item = try admission(root, source, identity, diagnostic: { phase in phases.withLock { $0.append(phase) } }); try item.createFreshRoot()
        XCTAssertThrowsError(try item.admit())
        XCTAssertTrue(phases.withLock { $0.contains("validation-semantic-invalid") })
        try assertIncomplete(root)
        XCTAssertEqual(try Data(contentsOf: database), before)
    }
    func testAdmitsValidatedSnapshotAndKeepsStageLease() async throws {
        let (root, source, identity) = try await fixture()
        let probe = Mutex(false)
        let phases = Mutex<[String]>([])
        let item = try admission(root, source, identity, before: { _, destination in
            let attrs = try FileManager.default.attributesOfItem(atPath: destination.path)
            guard (attrs[.size] as? NSNumber)?.intValue == 0,
                  try destination.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup == true else {
                throw RecoveryAdmissionError.invalidState
            }
            probe.withLock { $0 = true }
        }, diagnostic: { phase in phases.withLock { $0.append(phase) } })
        try item.createFreshRoot()
        let result: RecoveryAdmissionResult
        do { result = try item.admit() }
        catch { XCTFail("Synthetic admission failed at \(phases.withLock { $0 }): \(error)"); return }
        XCTAssertGreaterThan(result.copiedBytes, 0)
        XCTAssertTrue(probe.withLock { $0 })
        let stage = root.appendingPathComponent("stage-" + result.id.uuidString.lowercased())
        XCTAssertTrue(FileManager.default.fileExists(atPath: stage.appendingPathComponent("complete.version").path))
        XCTAssertThrowsError(try item.admit()) { XCTAssertEqual($0 as? RecoveryAdmissionError, .busy) }
    }
    func testWorkspaceMismatchAndCapacityFailBeforeStageCreation() async throws {
        let (root, source, identity) = try await fixture()
        let wrong = GuestWorkspaceIdentity(workspaceID: identity.workspaceID, deviceID: DeviceID(rawValue: UUID())!)
        let item = try admission(root, source, wrong)
        try item.createFreshRoot()
        XCTAssertThrowsError(try item.admit()) { XCTAssertEqual($0 as? RecoveryAdmissionError, .identityMismatch) }
        XCTAssertEqual(try FileManager.default.contentsOfDirectory(atPath: root.path).count, 2)
        let (root2, source2, identity2) = try await fixture()
        let limited = try admission(root2, source2, identity2, limits: .init(stages: 1, copiedBytes: 1))
        try limited.createFreshRoot()
        XCTAssertThrowsError(try limited.admit()) { XCTAssertEqual($0 as? RecoveryAdmissionError, .capacityExceeded) }
        XCTAssertEqual(try FileManager.default.contentsOfDirectory(atPath: root2.path).count, 2)
    }
    func testInterruptedStageAndUnknownEntryRemainAndBlock() async throws {
        let (root, source, identity) = try await fixture()
        let item = try admission(root, source, identity)
        try item.createFreshRoot()
        XCTAssertThrowsError(try item.admit(injecting: .afterDirectory))
        let entries = try Set(FileManager.default.contentsOfDirectory(atPath: root.path))
        XCTAssertEqual(entries.count, 3)
        XCTAssertThrowsError(try item.admit())
        XCTAssertEqual(try Set(FileManager.default.contentsOfDirectory(atPath: root.path)), entries)
    }
    func testChangedSourceAndUnpairedSidecarFailWithoutCompleting() async throws {
        let (root, source, identity) = try await fixture()
        let item = try admission(root, source, identity, before: { url, _ in
            let fd = Darwin.open(url.path, O_WRONLY | O_APPEND | O_NOFOLLOW)
            guard fd >= 0 else { throw RecoveryAdmissionError.unavailable }
            defer { _ = Darwin.close(fd) }
            var byte: UInt8 = 0
            guard Darwin.write(fd, &byte, 1) == 1 else { throw RecoveryAdmissionError.unavailable }
        })
        try item.createFreshRoot()
        XCTAssertThrowsError(try item.admit())
        let stageName = try XCTUnwrap(FileManager.default.contentsOfDirectory(atPath: root.path).first { $0.hasPrefix("stage-") })
        XCTAssertFalse(FileManager.default.fileExists(atPath: root.appendingPathComponent(stageName).appendingPathComponent("complete.version").path))
        let (root2, source2, identity2) = try await fixture()
        let sidecar = source2.appendingPathComponent("GuestRepository.sqlite-wal")
        XCTAssertTrue(FileManager.default.createFile(atPath: sidecar.path, contents: Data()))
        var file = sidecar; var values = URLResourceValues(); values.isExcludedFromBackup = true; try file.setResourceValues(values)
        let other = try admission(root2, source2, identity2); try other.createFreshRoot()
        XCTAssertThrowsError(try other.admit()) { XCTAssertEqual($0 as? RecoveryAdmissionError, .invalidState) }
    }
    func testSourceLinkAndProtectionFailurePreserveSource() async throws {
        let (root, source, identity) = try await fixture()
        let db = source.appendingPathComponent("GuestRepository.sqlite")
        let hardlink = source.deletingLastPathComponent().appendingPathComponent("hardlink")
        try FileManager.default.linkItem(at: db, to: hardlink)
        let original = try Data(contentsOf: db)
        let item = try admission(root, source, identity); try item.createFreshRoot()
        XCTAssertThrowsError(try item.admit())
        XCTAssertEqual(try Data(contentsOf: db), original)
        XCTAssertEqual(try Data(contentsOf: hardlink), original)
    }
    func testCompletionMarkerProtectionFailureBlocksAdmissionAndPreservesStage() async throws {
        let (root, source, identity) = try await fixture()
        let item = try admission(root, source, identity, check: { url in
            if url.lastPathComponent == "complete.version" { throw RecoveryAdmissionError.unavailable }
        })
        try item.createFreshRoot()
        let id = UUID()
        let directory = root.appendingPathComponent("stage-" + id.uuidString.lowercased())
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: false)
        try FileManager.default.createDirectory(at: directory.appendingPathComponent("snapshot"), withIntermediateDirectories: false)
        try FileManager.default.createDirectory(at: directory.appendingPathComponent("reference"), withIntermediateDirectories: false)
        let marker = "recovery-admission-stage:1\nworkspace:\(identity.workspaceID.rawValue.uuidString.lowercased())\npurpose:repositoryRecoveryCandidate\nid:\(id.uuidString.lowercased())\n"
        let files: [(String, Data)] = [(".stage.lock", Data()), ("stage.version", Data(marker.utf8)),
                                      ("complete.version", Data("complete:1\nbytes:1\n".utf8)),
                                      ("snapshot/snapshot.sqlite", Data([1])), ("reference/reference.sqlite", Data([1]))]
        for (name, data) in files { XCTAssertTrue(FileManager.default.createFile(atPath: directory.appendingPathComponent(name).path, contents: data)) }
        let original = try Data(contentsOf: directory.appendingPathComponent("complete.version"))
        XCTAssertThrowsError(try item.admit())
        XCTAssertEqual(try Data(contentsOf: directory.appendingPathComponent("complete.version")), original)
        XCTAssertFalse(try FileManager.default.contentsOfDirectory(atPath: root.path).contains { $0.hasPrefix("stage-") && $0 != directory.lastPathComponent })
    }
    func testCorruptSourceCannotBecomeCompleteAndOriginalIsPreserved() async throws {
        let (root, source, identity) = try await fixture()
        let database = source.appendingPathComponent("GuestRepository.sqlite")
        let fd = Darwin.open(database.path, O_WRONLY | O_NOFOLLOW)
        XCTAssertGreaterThanOrEqual(fd, 0)
        var corrupt = [UInt8](repeating: 0, count: 32)
        XCTAssertEqual(Darwin.write(fd, &corrupt, corrupt.count), corrupt.count)
        XCTAssertEqual(Darwin.close(fd), 0)
        let original = try Data(contentsOf: database)
        let item = try admission(root, source, identity); try item.createFreshRoot()
        XCTAssertThrowsError(try item.admit())
        XCTAssertEqual(try Data(contentsOf: database), original)
        let stage = try XCTUnwrap(FileManager.default.contentsOfDirectory(atPath: root.path).first { $0.hasPrefix("stage-") })
        XCTAssertFalse(FileManager.default.fileExists(atPath: root.appendingPathComponent(stage).appendingPathComponent("complete.version").path))
    }
}
#endif
