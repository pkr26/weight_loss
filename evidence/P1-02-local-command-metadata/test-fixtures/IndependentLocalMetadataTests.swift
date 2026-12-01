import Foundation
import XCTest
@testable import DomainTypes

final class IndependentLocalMetadataTests: XCTestCase {
    func testEveryDocumentedScopeAndNoImpliedConsent() {
        let expected: Set<LocalDeliveryScope> = [.localOnly, .appSync, .externalHealthSync, .journalSync, .medicationSync, .serverControl]
        XCTAssertEqual(Set(LocalDeliveryScope.allCases), expected)
        XCTAssertEqual(LocalDeliveryScope.localOnly.cloudDelivery, .prohibited)
        for scope in expected.subtracting([.localOnly]) {
            XCTAssertEqual(scope.cloudDelivery, .requiresAdditionalChecks, "\(scope) must not imply authorization")
        }
    }

    func testGuestMetadataRetainsTypedLocalIdentityWithoutAccount() throws {
        let workspace = try XCTUnwrap(WorkspaceID(rawValue: UUID(uuidString: "0d41d465-9cdd-4b2d-82b3-8d7ac2e7792d")!))
        let command = try XCTUnwrap(CommandID(rawValue: UUID(uuidString: "a74854c0-e88d-4e36-b82c-42f3c19cb204")!))
        let device = try XCTUnwrap(DeviceID(rawValue: UUID(uuidString: "73d9d89a-0a49-4028-9461-a76f3e1ccc40")!))
        let instant = try XCTUnwrap(Instant(millisecondsSince1970: -1))
        let metadata = LocalCommandMetadata(workspaceID: workspace, commandID: command, deviceID: device, occurredAt: instant, deliveryScope: .localOnly)
        XCTAssertEqual(metadata.workspaceID, workspace)
        XCTAssertEqual(metadata.commandID, command)
        XCTAssertEqual(metadata.deviceID, device)
        XCTAssertEqual(metadata.occurredAt, instant)
        XCTAssertEqual(metadata.deliveryScope.cloudDelivery, .prohibited)
        XCTAssertEqual(Set([metadata, metadata]).count, 1)
    }

    func testAllValuesAreSendable() {
        func requireSendable<T: Sendable>(_: T.Type) {}
        requireSendable(LocalCommandMetadata.self)
        requireSendable(LocalDeliveryScope.self)
        requireSendable(CloudDeliveryDisposition.self)
    }
}
