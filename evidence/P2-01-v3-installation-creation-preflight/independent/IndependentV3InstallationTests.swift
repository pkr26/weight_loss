#if DEBUG
import DomainTypes
import Foundation
import ProtectedLocalStore
import Synchronization
import XCTest

@MainActor
final class IndependentV3InstallationTests: XCTestCase {
    func testUnreadablePersistedIdentityDoesNotAllocateLocatorThenExactRetrySucceeds() throws {
        let parent = try freshParent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let identityDir = parent.appendingPathComponent("installation", isDirectory: true)
        let locator = parent.appendingPathComponent("locator", isDirectory: true)
        let workspace = parent.appendingPathComponent("workspace", isDirectory: true)
        let store = try GuestWorkspaceIdentityStore(syntheticDirectory: identityDir, protectionCheck: { _ in })
        let installation = try store.createFresh()
        let record = identityDir.appendingPathComponent("identity.v1")
        let original = try Data(contentsOf: record)
        let canary = parent.appendingPathComponent("unrelated-synthetic")
        let canaryBytes = Data("synthetic untouched".utf8)
        try canaryBytes.write(to: canary)
        let instance = try V3WorkspaceLifecycle(
            syntheticRoot: locator, syntheticWorkspaceRoot: workspace, deviceID: installation.deviceID,
            protectionCheck: { _ in }, readInstallationDeviceID: { try store.loadExisting().deviceID }
        )
        let broken = Data("synthetic identity parse failure".utf8)
        try overwrite(record, with: broken)
        XCTAssertThrowsError(try store.loadExisting())
        XCTAssertThrowsError(try instance.createFreshWorkspace()) {
            XCTAssertEqual($0 as? V3WorkspaceLifecycleError, .unavailable)
        }
        XCTAssertEqual(Set(try FileManager.default.contentsOfDirectory(atPath: parent.path)),
                       ["installation", "unrelated-synthetic"])
        XCTAssertEqual(try Data(contentsOf: record), broken)
        XCTAssertEqual(try Data(contentsOf: canary), canaryBytes)

        try overwrite(record, with: original)
        let owner = try instance.createFreshWorkspace()
        XCTAssertEqual(owner.identity.deviceID, installation.deviceID)
        XCTAssertEqual(try store.loadExisting(), installation)
        XCTAssertTrue(FileManager.default.fileExists(atPath: locator.appendingPathComponent("locator.active").path))
        XCTAssertEqual(try Data(contentsOf: canary), canaryBytes)
    }

    func testSwappingValidPersistedInstallationAfterMarkerKeepsOnlyInterruptedLocator() throws {
        let parent = try freshParent()
        defer { try? FileManager.default.removeItem(at: parent) }
        let initialPath = parent.appendingPathComponent("initial", isDirectory: true)
        let replacementPath = parent.appendingPathComponent("replacement", isDirectory: true)
        let locator = parent.appendingPathComponent("locator", isDirectory: true)
        let workspace = parent.appendingPathComponent("workspace", isDirectory: true)
        let initialStore = try GuestWorkspaceIdentityStore(syntheticDirectory: initialPath, protectionCheck: { _ in })
        let replacementStore = try GuestWorkspaceIdentityStore(syntheticDirectory: replacementPath, protectionCheck: { _ in })
        let first = try initialStore.createFresh()
        let second = try replacementStore.createFresh()
        XCTAssertNotEqual(first.deviceID, second.deviceID)
        let initialRecord = initialPath.appendingPathComponent("identity.v1")
        let replacementRecord = replacementPath.appendingPathComponent("identity.v1")
        let initialBytes = try Data(contentsOf: initialRecord)
        let replacementBytes = try Data(contentsOf: replacementRecord)
        let current = Mutex(initialStore)
        let instance = try V3WorkspaceLifecycle(
            syntheticRoot: locator, syntheticWorkspaceRoot: workspace, deviceID: first.deviceID,
            protectionCheck: { _ in }, boundary: { step in
                if step == .beforeWorkspaceCreation {
                    current.withLock { $0 = replacementStore }
                }
            },
            readInstallationDeviceID: { try current.withLock { try $0.loadExisting().deviceID } }
        )

        XCTAssertThrowsError(try instance.createFreshWorkspace()) {
            XCTAssertEqual($0 as? V3WorkspaceLifecycleError, .indeterminate)
        }
        XCTAssertFalse(FileManager.default.fileExists(atPath: workspace.path))
        XCTAssertFalse(FileManager.default.fileExists(atPath: locator.appendingPathComponent("locator.active").path))
        let started = locator.appendingPathComponent("creation.started")
        let marker = try Data(contentsOf: started)
        let expectedDevice = first.deviceID.rawValue.uuidString.lowercased()
        XCTAssertTrue(String(decoding: marker, as: UTF8.self).contains("device:\(expectedDevice)\n"))
        XCTAssertThrowsError(try instance.createFreshWorkspace()) {
            XCTAssertEqual($0 as? V3WorkspaceLifecycleError, .invalidState)
        }
        current.withLock { $0 = initialStore }
        XCTAssertThrowsError(try instance.openExistingWorkspace()) {
            XCTAssertEqual($0 as? V3WorkspaceLifecycleError, .uncertain)
        }
        XCTAssertThrowsError(try instance.createFreshWorkspace()) {
            XCTAssertEqual($0 as? V3WorkspaceLifecycleError, .invalidState)
        }
        XCTAssertEqual(try Data(contentsOf: started), marker)
        XCTAssertEqual(try Data(contentsOf: initialRecord), initialBytes)
        XCTAssertEqual(try Data(contentsOf: replacementRecord), replacementBytes)
    }

    private func freshParent() throws -> URL {
        let parent = FileManager.default.temporaryDirectory
            .appendingPathComponent("v3-independent-" + UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: false)
        return parent
    }

    private func overwrite(_ url: URL, with data: Data) throws {
        let file = try FileHandle(forWritingTo: url)
        defer { try? file.close() }
        try file.truncate(atOffset: 0)
        try file.write(contentsOf: data)
        try file.synchronize()
    }
}
#endif
