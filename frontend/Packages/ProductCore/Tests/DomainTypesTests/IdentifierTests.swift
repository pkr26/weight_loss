import Foundation
import XCTest
@testable import DomainTypes

final class IdentifierTests: XCTestCase {
    // The command ID from Contracts/v1/fixtures/fast-end.json.
    private let wireID = "3e1471aa-ce01-4df8-b3d0-ea80be764925"

    func testEachIdentifierRoundTripsAsCanonicalSingleJSONString() throws {
        try assertRoundTrip(RecordID.self)
        try assertRoundTrip(WorkspaceID.self)
        try assertRoundTrip(DeviceID.self)
        try assertRoundTrip(CommandID.self)
    }

    func testIdentifierTypesRemainDistinctForTheSameUUID() throws {
        let uuid = try XCTUnwrap(UUID(uuidString: wireID))
        let ids: Set<AnyHashable> = [
            AnyHashable(try XCTUnwrap(RecordID(rawValue: uuid))),
            AnyHashable(try XCTUnwrap(WorkspaceID(rawValue: uuid))),
            AnyHashable(try XCTUnwrap(DeviceID(rawValue: uuid))),
            AnyHashable(try XCTUnwrap(CommandID(rawValue: uuid)))
        ]
        XCTAssertEqual(ids.count, 4)
    }

    func testRejectsNoncanonicalAndInvalidWireIdentifiers() throws {
        let invalid = [
            "\"3E1471AA-CE01-4DF8-B3D0-EA80BE764925\"", // uppercase
            "\"3e1471aa-ce01-1df8-b3d0-ea80be764925\"", // not v4
            "\"3e1471aa-ce01-4df8-73d0-ea80be764925\"", // wrong variant
            "\"not-a-uuid\"", "null", "123", "{}"
        ]
        for json in invalid {
            let data = Data(json.utf8)
            XCTAssertThrowsError(try JSONDecoder().decode(RecordID.self, from: data), json)
            XCTAssertThrowsError(try JSONDecoder().decode(WorkspaceID.self, from: data), json)
            XCTAssertThrowsError(try JSONDecoder().decode(DeviceID.self, from: data), json)
            XCTAssertThrowsError(try JSONDecoder().decode(CommandID.self, from: data), json)
        }
    }

    func testRawInitializersRejectNonV4AndNonRFCVariantUUIDs() throws {
        for text in ["3e1471aa-ce01-1df8-b3d0-ea80be764925", "3e1471aa-ce01-4df8-73d0-ea80be764925"] {
            let uuid = try XCTUnwrap(UUID(uuidString: text))
            XCTAssertNil(RecordID(rawValue: uuid))
            XCTAssertNil(WorkspaceID(rawValue: uuid))
            XCTAssertNil(DeviceID(rawValue: uuid))
            XCTAssertNil(CommandID(rawValue: uuid))
        }
    }

    private func assertRoundTrip<T: RawRepresentable & Codable & Equatable>(
        _ type: T.Type,
        file: StaticString = #filePath,
        line: UInt = #line
    ) throws where T.RawValue == UUID {
        let uuid = try XCTUnwrap(UUID(uuidString: wireID), file: file, line: line)
        let id = try XCTUnwrap(T(rawValue: uuid), file: file, line: line)
        let data = try JSONEncoder().encode(id)
        XCTAssertEqual(String(decoding: data, as: UTF8.self), "\"\(wireID)\"", file: file, line: line)
        XCTAssertEqual(try JSONDecoder().decode(type, from: data), id, file: file, line: line)
        XCTAssertEqual(id.rawValue, uuid, file: file, line: line)
    }
}
