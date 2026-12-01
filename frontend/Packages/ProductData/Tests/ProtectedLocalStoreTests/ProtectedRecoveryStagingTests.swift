#if DEBUG
import Foundation
import XCTest
@testable import ProtectedLocalStore

@MainActor
final class ProtectedRecoveryStagingTests: XCTestCase {
    private func location() throws -> URL {
        let base = ProcessInfo.processInfo.environment["WL_P2_TEST_ROOT"].map { URL(fileURLWithPath: $0, isDirectory: true) }
            ?? FileManager.default.temporaryDirectory
        let parent = base.appendingPathComponent("recovery-stage-test-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: false)
        return parent.appendingPathComponent("root", isDirectory: true)
    }
    private func staging(_ root: URL) throws -> ProtectedRecoveryStaging {
        try ProtectedRecoveryStaging(syntheticRoot: root, protectionCheck: { _ in })
    }
    func testRootAndStageAreProtectedFromConcurrentCleanup() throws {
        let root = try location()
        let manager = try staging(root)
        try manager.createFreshRoot()
        try manager.openExistingRoot()
        XCTAssertThrowsError(try manager.createFreshRoot()) { XCTAssertEqual($0 as? RecoveryStagingError, .invalidState) }
        let id = try manager.createSyntheticStage()
        let directory = root.appendingPathComponent("stage-" + id.uuidString.lowercased())
        XCTAssertEqual(Set(try FileManager.default.contentsOfDirectory(atPath: directory.path)),
                       [".stage.lock", "stage.version", "fixture.bin", "complete.version"])
        for url in [root, directory, directory.appendingPathComponent("fixture.bin")] {
            var fresh = url
            fresh.removeCachedResourceValue(forKey: .isExcludedFromBackupKey)
            XCTAssertEqual(try fresh.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup, true)
        }
        XCTAssertThrowsError(try manager.cleanupSyntheticStage(id: id)) { XCTAssertEqual($0 as? RecoveryStagingError, .busy) }
        XCTAssertTrue(FileManager.default.fileExists(atPath: directory.appendingPathComponent("fixture.bin").path))
    }
    func testUnknownRootEntriesAndSymlinksFailWithoutDeletion() throws {
        let root = try location()
        let manager = try staging(root)
        try manager.createFreshRoot()
        let unknown = root.appendingPathComponent("unknown")
        try Data("preserve".utf8).write(to: unknown)
        XCTAssertThrowsError(try manager.openExistingRoot())
        XCTAssertEqual(try Data(contentsOf: unknown), Data("preserve".utf8))
        try FileManager.default.removeItem(at: unknown)
        let stage = root.appendingPathComponent("stage-" + UUID().uuidString.lowercased())
        let target = root.deletingLastPathComponent().appendingPathComponent("outside")
        try FileManager.default.createDirectory(at: target, withIntermediateDirectories: false)
        try FileManager.default.createSymbolicLink(at: stage, withDestinationURL: target)
        XCTAssertThrowsError(try manager.openExistingRoot()) { XCTAssertEqual($0 as? RecoveryStagingError, .invalidState) }
        XCTAssertTrue(FileManager.default.fileExists(atPath: target.path))
    }
    func testPartialStagesArePreservedAndNeverAdopted() throws {
        for point in [SyntheticStageFailure.afterDirectory, .afterLock, .afterMarker, .afterPayload] {
            let root = try location()
            let manager = try staging(root)
            try manager.createFreshRoot()
            XCTAssertThrowsError(try manager.createSyntheticStage(injecting: point))
            let names = try FileManager.default.contentsOfDirectory(atPath: root.path).filter { $0.hasPrefix("stage-") }
            XCTAssertEqual(names.count, 1)
            let id = try XCTUnwrap(UUID(uuidString: String(try XCTUnwrap(names.first).dropFirst(6))))
            let directory = root.appendingPathComponent(try XCTUnwrap(names.first))
            let before = Set(try FileManager.default.contentsOfDirectory(atPath: directory.path))
            XCTAssertThrowsError(try manager.cleanupSyntheticStage(id: id))
            XCTAssertEqual(Set(try FileManager.default.contentsOfDirectory(atPath: directory.path)), before)
        }
    }
    func testProtectionFailurePreventsWritingPayload() throws {
        let root = try location()
        let manager = try staging(root)
        try manager.createFreshRoot()
        let fail = try ProtectedRecoveryStaging(syntheticRoot: root, protectionCheck: { url in
            if url.lastPathComponent == "fixture.bin" { throw RecoveryStagingError.unavailable }
        })
        XCTAssertThrowsError(try fail.createSyntheticStage()) { XCTAssertEqual($0 as? RecoveryStagingError, .unavailable) }
        let name = try XCTUnwrap(FileManager.default.contentsOfDirectory(atPath: root.path).first { $0.hasPrefix("stage-") })
        let file = root.appendingPathComponent(name).appendingPathComponent("fixture.bin")
        XCTAssertEqual(try Data(contentsOf: file), Data())
    }
    func testBackupFlagResetAndMissingRootFailClosed() throws {
        let root = try location()
        let manager = try staging(root)
        XCTAssertThrowsError(try manager.openExistingRoot())
        XCTAssertFalse(FileManager.default.fileExists(atPath: root.path))
        try manager.createFreshRoot()
        var url = URL(fileURLWithPath: root.path, isDirectory: true)
        var values = URLResourceValues()
        values.isExcludedFromBackup = false
        try url.setResourceValues(values)
        XCTAssertThrowsError(try manager.openExistingRoot()) { XCTAssertEqual($0 as? RecoveryStagingError, .unavailable) }
    }
    func testSyntheticRootRejectsParentSymlinkAndOutsideTemporaryDirectory() throws {
        let root = try location()
        let link = root.deletingLastPathComponent().appendingPathComponent("link")
        try FileManager.default.createSymbolicLink(at: link, withDestinationURL: root.deletingLastPathComponent())
        XCTAssertThrowsError(try ProtectedRecoveryStaging(syntheticRoot: link.appendingPathComponent("root"), protectionCheck: { _ in }))
        XCTAssertThrowsError(try ProtectedRecoveryStaging(syntheticRoot: URL(fileURLWithPath: "/"), protectionCheck: { _ in }))
    }
    #if targetEnvironment(simulator)
    func testPlatformVerifierFailsClosedWhenProtectionMetadataUnavailable() throws {
        let root = try location()
        let manager = try ProtectedRecoveryStaging(syntheticRootWithPlatformVerifier: root)
        XCTAssertThrowsError(try manager.createFreshRoot()) { XCTAssertEqual($0 as? RecoveryStagingError, .unavailable) }
        XCTAssertFalse(FileManager.default.fileExists(atPath: root.appendingPathComponent("root.version").path))
    }
    #endif
}
#endif
