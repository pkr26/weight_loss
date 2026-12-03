#if DEBUG
import Darwin
import DomainTypes
import Foundation
import SQLite3
import Synchronization
import XCTest
@testable import ProtectedLocalStore

@MainActor
final class IndependentRecoveryLockTests: XCTestCase {
    func testActualRecoveryLockStatAcceptsCtimeDriftAndRejectsMetadataAndIdentityChanges() throws {
        let parent = try freshParent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let lock = parent.appendingPathComponent(".synthetic.lock")
        let fd = Darwin.open(lock.path, O_RDWR | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0o600)
        guard fd >= 0 else { throw ProbeError.posix }
        defer { _ = Darwin.close(fd) }
        let (before, pathAfter) = try Self.churnCtime(fd: fd, path: lock)
        XCTAssertEqual(before.st_size, 0)
        XCTAssertTrue(RecoveryAdmission.matchesLockFile(before, pathAfter))

        var changed = pathAfter
        changed.st_mode ^= 0o040
        XCTAssertFalse(RecoveryAdmission.matchesLockFile(before, changed), "permission mode differs")
        changed = pathAfter
        changed.st_mtimespec.tv_sec += 1
        XCTAssertFalse(RecoveryAdmission.matchesLockFile(before, changed), "mtime differs")
        changed = pathAfter
        changed.st_size += 1
        XCTAssertFalse(RecoveryAdmission.matchesLockFile(before, changed), "size differs")

        try FileManager.default.moveItem(at: lock, to: parent.appendingPathComponent("preserved-inode"))
        let replacement = Darwin.open(lock.path, O_RDWR | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0o600)
        guard replacement >= 0 else { throw ProbeError.posix }
        defer { _ = Darwin.close(replacement) }
        var other = stat()
        XCTAssertEqual(lstat(lock.path, &other), 0)
        XCTAssertNotEqual(before.st_ino, other.st_ino)
        XCTAssertFalse(RecoveryAdmission.matchesLockFile(before, other))
    }

    func testChangedDatabaseCtimeAloneStillPreventsCompletingRecoveryCopy() throws {
        let parent = try freshParent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let source = parent.appendingPathComponent("snapshot-source", isDirectory: true)
        let root = parent.appendingPathComponent("recovery", isDirectory: true)
        let live = parent.appendingPathComponent("live", isDirectory: true)
        let identity = GuestWorkspaceIdentity(workspaceID: try XCTUnwrap(WorkspaceID(rawValue: UUID())),
                                              deviceID: try XCTUnwrap(DeviceID(rawValue: UUID())))
        let repo = try GuestLocalRepository(syntheticDirectory: live, identity: identity, mode: .createFresh,
                                            protectionCheck: { _ in })
        withExtendedLifetime(repo) {}
        try FileManager.default.createDirectory(at: source, withIntermediateDirectories: false)
        try RepositoryStorage.exclude(source)
        for filename in [".guest-repository.lock", "repository.version"] {
            let destination = source.appendingPathComponent(filename)
            try FileManager.default.copyItem(at: live.appendingPathComponent(filename), to: destination)
            try RepositoryStorage.exclude(destination)
        }
        let database = source.appendingPathComponent("GuestRepository.sqlite")
        try makeSnapshot(from: live.appendingPathComponent("GuestRepository.sqlite"), to: database)
        try RepositoryStorage.exclude(database)
        let original = try Data(contentsOf: database)
        let churned = Mutex(false)
        let admission = try RecoveryAdmission(syntheticRoot: root, syntheticSource: source, identity: identity,
                                              purpose: .repositoryRecoveryCandidate,
                                              limits: .init(stages: 2, copiedBytes: 10_000_000),
                                              protectionCheck: { _ in }, beforeCopy: { url, _ in
            guard url.lastPathComponent == "GuestRepository.sqlite" else { return }
            let fd = Darwin.open(url.path, O_RDONLY | O_NOFOLLOW | O_CLOEXEC)
            guard fd >= 0 else { throw ProbeError.posix }
            defer { _ = Darwin.close(fd) }
            _ = try Self.churnCtime(fd: fd, path: url)
            churned.withLock { $0 = true }
        })
        try admission.createFreshRoot()
        XCTAssertThrowsError(try admission.admit()) {
            XCTAssertEqual($0 as? RecoveryAdmissionError, .invalidState)
        }
        XCTAssertTrue(churned.withLock { $0 })
        XCTAssertEqual(try Data(contentsOf: database), original)
        let stages = try FileManager.default.contentsOfDirectory(atPath: root.path)
            .filter { $0.hasPrefix("stage-") }
        let stage = try XCTUnwrap(stages.first)
        XCTAssertEqual(stages.count, 1)
        XCTAssertFalse(FileManager.default.fileExists(atPath: root.appendingPathComponent(stage + "/complete.version").path))
    }

    private enum ProbeError: Error { case posix, unexpectedMetadata, sqlite }

    private func freshParent() throws -> URL {
        let parent = FileManager.default.temporaryDirectory
            .appendingPathComponent("recovery-independent-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: false)
        return parent
    }

    nonisolated private static func churnCtime(fd: Int32, path: URL) throws -> (stat, stat) {
        var before = stat()
        var after = stat()
        guard fstat(fd, &before) == 0 else { throw ProbeError.posix }
        let permissions = before.st_mode & 0o777
        usleep(10_000)
        guard fchmod(fd, permissions ^ 0o200) == 0,
              fchmod(fd, permissions) == 0, lstat(path.path, &after) == 0 else { throw ProbeError.posix }
        guard before.st_dev == after.st_dev, before.st_ino == after.st_ino, before.st_size == after.st_size,
              before.st_mode == after.st_mode, before.st_nlink == after.st_nlink,
              before.st_mtimespec.tv_sec == after.st_mtimespec.tv_sec,
              before.st_mtimespec.tv_nsec == after.st_mtimespec.tv_nsec,
              before.st_ctimespec.tv_sec != after.st_ctimespec.tv_sec
                || before.st_ctimespec.tv_nsec != after.st_ctimespec.tv_nsec else { throw ProbeError.unexpectedMetadata }
        return (before, after)
    }

    private func makeSnapshot(from source: URL, to copy: URL) throws {
        var input: OpaquePointer?
        var output: OpaquePointer?
        defer { if let input { _ = sqlite3_close(input) } }
        defer { if let output { _ = sqlite3_close(output) } }
        guard sqlite3_open_v2(source.path, &input, SQLITE_OPEN_READONLY, nil) == SQLITE_OK,
              sqlite3_open_v2(copy.path, &output, SQLITE_OPEN_READWRITE | SQLITE_OPEN_CREATE, nil) == SQLITE_OK,
              let backup = sqlite3_backup_init(output, "main", input, "main") else { throw ProbeError.sqlite }
        let result = sqlite3_backup_step(backup, -1)
        let completed = sqlite3_backup_finish(backup)
        guard result == SQLITE_DONE, completed == SQLITE_OK else { throw ProbeError.sqlite }
    }
}
#endif
