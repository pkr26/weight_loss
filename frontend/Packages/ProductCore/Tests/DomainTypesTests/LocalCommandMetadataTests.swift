import Foundation
import XCTest
@testable import DomainTypes

final class LocalCommandMetadataTests: XCTestCase {
    func testLocalOnlyIsProhibitedAndOtherScopesStillRequireChecks() {
        XCTAssertEqual(LocalDeliveryScope.localOnly.cloudDelivery, .prohibited)
        let scoped: [LocalDeliveryScope] = [
            .appSync, .externalHealthSync, .journalSync, .medicationSync, .serverControl
        ]
        XCTAssertEqual(Set(LocalDeliveryScope.allCases), Set(scoped + [.localOnly]))
        for scope in scoped {
            XCTAssertEqual(scope.cloudDelivery, .requiresAdditionalChecks)
        }
    }

    func testScopeNamesMatchLocalPersistenceContract() {
        XCTAssertEqual(Set(LocalDeliveryScope.allCases.map(\.rawValue)), Set([
            "localOnly", "appSync", "externalHealthSync", "journalSync", "medicationSync", "serverControl"
        ]))
        XCTAssertNil(LocalDeliveryScope(rawValue: "local-only"))
        XCTAssertNil(LocalDeliveryScope(rawValue: ""))
    }

    func testGuestLocalMetadataRetainsDistinctIdentityAndTimestamp() throws {
        let workspace = try XCTUnwrap(WorkspaceID(rawValue: UUID(uuidString: "a1010f25-eae1-48e0-ae19-1419458820a0")!))
        let command = try XCTUnwrap(CommandID(rawValue: UUID(uuidString: "b1010f25-eae1-48e0-ae19-1419458820a0")!))
        let device = try XCTUnwrap(DeviceID(rawValue: UUID(uuidString: "c1010f25-eae1-48e0-ae19-1419458820a0")!))
        let instant = try XCTUnwrap(Instant(millisecondsSince1970: 0))
        let metadata = LocalCommandMetadata(
            workspaceID: workspace, commandID: command, deviceID: device,
            occurredAt: instant, deliveryScope: .localOnly
        )

        XCTAssertEqual(metadata.workspaceID, workspace)
        XCTAssertEqual(metadata.commandID, command)
        XCTAssertEqual(metadata.deviceID, device)
        XCTAssertEqual(metadata.occurredAt, instant)
        XCTAssertEqual(metadata.deliveryScope.cloudDelivery, .prohibited)
        assertSendable(metadata)
    }

    func testScopeAndCommandIdentityAffectEquality() throws {
        let workspace = try XCTUnwrap(WorkspaceID(rawValue: UUID(uuidString: "a1010f25-eae1-48e0-ae19-1419458820a0")!))
        let command = try XCTUnwrap(CommandID(rawValue: UUID(uuidString: "b1010f25-eae1-48e0-ae19-1419458820a0")!))
        let anotherCommand = try XCTUnwrap(CommandID(rawValue: UUID(uuidString: "d1010f25-eae1-48e0-ae19-1419458820a0")!))
        let device = try XCTUnwrap(DeviceID(rawValue: UUID(uuidString: "c1010f25-eae1-48e0-ae19-1419458820a0")!))
        let instant = try XCTUnwrap(Instant(millisecondsSince1970: 0))
        let local = LocalCommandMetadata(workspaceID: workspace, commandID: command, deviceID: device,
                                         occurredAt: instant, deliveryScope: .localOnly)
        let sync = LocalCommandMetadata(workspaceID: workspace, commandID: command, deviceID: device,
                                        occurredAt: instant, deliveryScope: .appSync)
        let another = LocalCommandMetadata(workspaceID: workspace, commandID: anotherCommand, deviceID: device,
                                           occurredAt: instant, deliveryScope: .localOnly)
        XCTAssertNotEqual(local, sync)
        XCTAssertNotEqual(local, another)
    }

    private func assertSendable<T: Sendable>(_ value: T) {}
}
