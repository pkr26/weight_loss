import Foundation
import XCTest
import DomainTypes

final class IndependentContractTests: XCTestCase {
    struct Command: Decodable {
        let command_id: CommandID
        let device_id: DeviceID
        let aggregate_id: RecordID
    }
    struct Accepted: Decodable {
        struct Snapshot: Decodable { let id: RecordID }
        let command_id: CommandID
        let aggregate_id: RecordID
        let snapshot: Snapshot
    }
    func testActualWireFixtures() throws {
        let root = URL(fileURLWithPath: "/tmp/p1-02-independent.plJnAi/contracts/fixtures")
        let command = try JSONDecoder().decode(Command.self, from: Data(contentsOf: root.appendingPathComponent("fast-end.json")))
        let accepted = try JSONDecoder().decode(Accepted.self, from: Data(contentsOf: root.appendingPathComponent("accepted.json")))
        XCTAssertEqual(command.command_id.rawValue.uuidString.lowercased(), "3e1471aa-ce01-4df8-b3d0-ea80be764925")
        XCTAssertEqual(command.device_id.rawValue.uuidString.lowercased(), "d9c44985-2825-49d8-92c1-eac60c19e09e")
        XCTAssertEqual(command.aggregate_id.rawValue.uuidString.lowercased(), "eaed786e-6f22-4f80-858c-07cd92876de3")
        XCTAssertEqual(command.command_id, accepted.command_id)
        XCTAssertEqual(command.aggregate_id, accepted.aggregate_id)
        XCTAssertEqual(accepted.aggregate_id, accepted.snapshot.id)
    }
    func testAllHexVersionAndVariantValuesMatchCanonicalSchema() throws {
        let schema = try JSONSerialization.jsonObject(with: Data(contentsOf: URL(fileURLWithPath: "/tmp/p1-02-independent.plJnAi/contracts/service.schema.json"))) as! [String: Any]
        let defs = schema["$defs"] as! [String: Any]
        let uuid = defs["uuid_v4"] as! [String: Any]
        let regex = try NSRegularExpression(pattern: uuid["pattern"] as! String)
        let hex = Array("0123456789abcdef")
        var candidates = ["", "3E1471AA-CE01-4DF8-B3D0-EA80BE764925", "3e1471aace014df8b3d0ea80be764925", " 3e1471aa-ce01-4df8-b3d0-ea80be764925", "3e1471aa-ce01-4df8-b3d0-ea80be764925\n", "not-a-uuid"]
        for version in hex { for variant in hex { candidates.append("3e1471aa-ce01-\(version)df8-\(variant)3d0-ea80be764925") } }
        for candidate in candidates {
            let range = NSRange(candidate.startIndex..<candidate.endIndex, in: candidate)
            let match = regex.firstMatch(in: candidate, range: range)
            let expected = match != nil && match!.range == range
            let data = try JSONEncoder().encode(candidate)
            XCTAssertEqual((try? JSONDecoder().decode(RecordID.self, from: data)) != nil, expected, candidate)
            XCTAssertEqual((try? JSONDecoder().decode(WorkspaceID.self, from: data)) != nil, expected, candidate)
            XCTAssertEqual((try? JSONDecoder().decode(DeviceID.self, from: data)) != nil, expected, candidate)
            XCTAssertEqual((try? JSONDecoder().decode(CommandID.self, from: data)) != nil, expected, candidate)
        }
    }
}
