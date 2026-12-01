import Foundation
import XCTest
@testable import DomainTypes

final class IndependentFastEndTests: XCTestCase {
    struct Case: Decodable { let name: String; let file: String; let expected: Bool; let rawAccepted: Bool }
    func testCrossRuntimeMatrixAndRoundTrips() throws {
        let root = URL(fileURLWithPath: "/tmp/p1-backend-independent.P8y5zW")
        let cases = try JSONDecoder().decode([Case].self, from: Data(contentsOf: root.appendingPathComponent("manifest.json")))
        XCTAssertEqual(cases.count, 183)
        for item in cases {
            let data = try Data(contentsOf: root.appendingPathComponent("cases").appendingPathComponent(item.file))
            var decoded: FastEndCommand?
            var diagnostic = "none"
            var leaked = false
            do { decoded = try FastEndCommand.decodeJSON(data) }
            catch {
                let description = String(reflecting: error)
                leaked = description.contains("SECRET_CANARY") || String(reflecting: (error as NSError).userInfo).contains("SECRET_CANARY") || error.localizedDescription.contains("SECRET_CANARY")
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
        let data = try Data(contentsOf: URL(fileURLWithPath: "/tmp/p1-backend-independent.P8y5zW/Contracts/v1/fixtures/fast-end.json"))
        XCTAssertThrowsError(try JSONDecoder().decode(FastEndCommand.self, from: data))
        let spoofed = JSONDecoder(); spoofed.userInfo[CodingUserInfoKey(rawValue: "DomainTypes.strictFastEndJSON")!] = true
        XCTAssertThrowsError(try spoofed.decode(FastEndCommand.self, from: data))
        XCTAssertThrowsError(try JSONDecoder().decode(FastEndPrecondition.self, from: Data("{\"kind\":\"revision\",\"revision\":1.0}".utf8)))
    }
}

extension IndependentFastEndTests {
    func testScannerUnicodeIdentityAndDepthBoundary() throws {
        let root = URL(fileURLWithPath: "/tmp/p1-backend-independent.P8y5zW")
        let cases = try JSONDecoder().decode([Case].self, from: Data(contentsOf: root.appendingPathComponent("manifest.json")))
        let checks: [(String, Bool)] = [
            ("escaped_single_schema", true), ("escaped_duplicate_schema", false),
            ("same_duplicate_schema", false), ("escaped_duplicate_revision", false),
            ("nested_duplicate_array", false), ("surrogate_pair_duplicate", false),
            ("unicode_canonical_distinct", true), ("depth_60", true),
            ("depth_62", true), ("depth_63", false), ("depth_64", false), ("depth_128", false)
        ]
        for (name, expected) in checks {
            let item = try XCTUnwrap(cases.first { $0.name == name })
            let data = try Data(contentsOf: root.appendingPathComponent("cases").appendingPathComponent(item.file))
            var scanner = UniqueKeyScanner(data)
            let success: Bool
            do { try scanner.validate(); success = true } catch { success = false }
            print("SCANNER_CASE \(name) python_raw=\(item.rawAccepted) scanner=\(success)")
            XCTAssertEqual(success, expected, name)
        }
        var disjoint = UniqueKeyScanner(Data("{\"outer\":[{\"x\":1},{\"x\":2}]}".utf8))
        XCTAssertNoThrow(try disjoint.validate())
    }
    func testDirectReasonAndPayloadErrorsDoNotExposeValues() throws {
        for (name, data) in [("reason", Data("\"SECRET_CANARY\"".utf8)), ("payload", Data("{\"end_at\":\"2026-11-14T16:00:00.000Z\",\"end_reason\":\"SECRET_CANARY\"}".utf8))] {
            do {
                if name == "reason" { _ = try JSONDecoder().decode(FastEndReason.self, from: data) }
                else { _ = try JSONDecoder().decode(FastEndPayload.self, from: data) }
                XCTFail("Invalid \(name) accepted")
            } catch {
                XCTAssertFalse(String(reflecting: error).contains("SECRET_CANARY"), name)
                XCTAssertFalse(String(reflecting: (error as NSError).userInfo).contains("SECRET_CANARY"), name)
            }
        }
    }
}
