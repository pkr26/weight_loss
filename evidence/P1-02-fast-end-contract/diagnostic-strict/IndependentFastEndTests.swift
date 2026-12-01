import Foundation
import XCTest
import DomainTypes

final class IndependentFastEndTests: XCTestCase {
    struct Case: Decodable { let name: String; let file: String; let expected: Bool; let rawAccepted: Bool }
    func testCrossRuntimeMatrixAndRoundTrips() throws {
        let root = URL(fileURLWithPath: "/tmp/p1-fast-end-final.mXWCKr")
        let cases = try JSONDecoder().decode([Case].self, from: Data(contentsOf: root.appendingPathComponent("manifest.json")))
        XCTAssertEqual(cases.count, 168)
        for item in cases {
            let data = try Data(contentsOf: root.appendingPathComponent("cases").appendingPathComponent(item.file))
            var decoded: FastEndCommand?
            var diagnostic = "none"
            var leaked = false
            do { decoded = try FastEndCommand.decodeJSON(data) }
            catch {
                let description = String(reflecting: error)
                leaked = description.contains("SECRET_CANARY")
                if description.contains("duplicate object key") { diagnostic = "scanner" }
                else if description.contains("Unexpected field") { diagnostic = "unknown-key" }
                else { diagnostic = "other" }
            }
            print("INDEPENDENT_CASE \(item.name) python_raw=\(item.rawAccepted) python_contract=\(item.expected) swift=\(decoded != nil) diagnostic=\(diagnostic) leaked=\(leaked)")
            XCTAssertEqual(decoded != nil, item.expected, item.name)
            XCTAssertFalse(leaked, "Decoder error exposed supplied value for \(item.name)")
            if let decoded, item.expected {
                let encoded = try JSONEncoder().encode(decoded)
                XCTAssertEqual(try FastEndCommand.decodeJSON(encoded), decoded, item.name)
                let input = try XCTUnwrap(JSONSerialization.jsonObject(with: data) as? NSDictionary)
                let output = try XCTUnwrap(JSONSerialization.jsonObject(with: encoded) as? NSDictionary)
                XCTAssertEqual(input, output, "object roundtrip \(item.name)")
            }
        }
    }
    func testDecoderEntryCannotBypassStrictContext() throws {
        let data = try Data(contentsOf: URL(fileURLWithPath: "/tmp/p1-fast-end-final.mXWCKr/Contracts/v1/fixtures/fast-end.json"))
        XCTAssertThrowsError(try JSONDecoder().decode(FastEndCommand.self, from: data))
        let spoofed = JSONDecoder(); spoofed.userInfo[CodingUserInfoKey(rawValue: "DomainTypes.strictFastEndJSON")!] = true
        XCTAssertThrowsError(try spoofed.decode(FastEndCommand.self, from: data))
        XCTAssertThrowsError(try JSONDecoder().decode(FastEndPrecondition.self, from: Data("{\"kind\":\"revision\",\"revision\":1.0}".utf8)))
    }
}
