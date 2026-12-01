import Foundation
import XCTest
@testable import DomainTypes

final class FastEndCommandTests: XCTestCase {
    private func fixture(_ name: String = "fast-end") throws -> Data {
        let url = try XCTUnwrap(Bundle.module.url(forResource: name, withExtension: "json", subdirectory: "Fixtures"))
        return try Data(contentsOf: url)
    }

    func testActualContractFixturesDecodeAndRoundTrip() throws {
        for name in ["fast-end", "fast-end-identical-retry", "fast-end-local-dependency",
                     "fast-end-no-reason", "fast-end-no-reason-identical-retry"] {
            let original = try fixture(name)
            let command = try FastEndCommand.decodeJSON(original)
            let encoded = try JSONEncoder().encode(command)
            XCTAssertEqual(try FastEndCommand.decodeJSON(encoded), command)
            let expected = try XCTUnwrap(JSONSerialization.jsonObject(with: original) as? NSDictionary)
            let actual = try XCTUnwrap(JSONSerialization.jsonObject(with: encoded) as? NSDictionary)
            XCTAssertEqual(actual, expected, name)
        }
        let command = try FastEndCommand.decodeJSON(fixture())
        XCTAssertEqual(command.payload.endReason, .choseToEat)
        XCTAssertEqual(command.precondition, .revision(try XCTUnwrap(ServerRevision(rawValue: 4))))
    }

    func testAbsentReasonIsOmittedOnEncodingAndRetryIsIdentical() throws {
        let original = try fixture("fast-end-no-reason")
        XCTAssertEqual(original, try fixture("fast-end-no-reason-identical-retry"))
        let command = try FastEndCommand.decodeJSON(original)
        XCTAssertNil(command.payload.endReason)
        XCTAssertEqual(command, try FastEndCommand.decodeJSON(fixture("fast-end-no-reason-identical-retry")))
        let encoded = try JSONEncoder().encode(command)
        let object = try XCTUnwrap(JSONSerialization.jsonObject(with: encoded) as? [String: Any])
        let payload = try XCTUnwrap(object["payload"] as? [String: Any])
        XCTAssertNil(payload["end_reason"])
        XCTAssertEqual(try FastEndCommand.decodeJSON(encoded), command)
        let direct = FastEndPayload(endAt: command.payload.endAt)
        let directObject = try XCTUnwrap(JSONSerialization.jsonObject(with: JSONEncoder().encode(direct)) as? [String: Any])
        XCTAssertNil(directObject["end_reason"])
    }

    func testPresentReasonMustBeAValidNonNullString() throws {
        let object = try XCTUnwrap(JSONSerialization.jsonObject(with: fixture("fast-end-no-reason")) as? [String: Any])
        for value: Any in [NSNull(), true, 3, [], [:], "unknown", ""] {
            var candidate = object
            var payload = try XCTUnwrap(candidate["payload"] as? [String: Any])
            payload["end_reason"] = value
            candidate["payload"] = payload
            XCTAssertThrowsError(try FastEndCommand.decodeJSON(JSONSerialization.data(withJSONObject: candidate)))
        }
        let directNull = Data("{\"end_at\":\"2026-11-14T16:00:00.000Z\",\"end_reason\":null}".utf8)
        XCTAssertThrowsError(try JSONDecoder().decode(FastEndPayload.self, from: directNull))
        let directAbsent = Data("{\"end_at\":\"2026-11-14T16:00:00.000Z\"}".utf8)
        XCTAssertNil(try JSONDecoder().decode(FastEndPayload.self, from: directAbsent).endReason)
    }

    func testGenericDecoderCannotBypassStrictWireEntryPoint() throws {
        XCTAssertThrowsError(try JSONDecoder().decode(FastEndCommand.self, from: fixture()))
        XCTAssertThrowsError(try JSONDecoder().decode(FastEndPrecondition.self, from: Data("{\"kind\":\"revision\",\"revision\":1.0}".utf8)))
    }

    func testRevisionIntegerTokensAndBounds() throws {
        let source = try XCTUnwrap(String(data: fixture(), encoding: .utf8))
        for value in ["0", "1", "9223372036854775807"] {
            let data = Data(source.replacingOccurrences(of: "\"revision\": 4", with: "\"revision\": \(value)").utf8)
            XCTAssertNoThrow(try FastEndCommand.decodeJSON(data), value)
        }
        for value in ["-1", "9223372036854775808", "1.0", "1e0", "true", "\"1\"", "null"] {
            let data = Data(source.replacingOccurrences(of: "\"revision\": 4", with: "\"revision\": \(value)").utf8)
            XCTAssertThrowsError(try FastEndCommand.decodeJSON(data), value)
        }
        XCTAssertNil(ServerRevision(rawValue: -1))
    }

    func testSchemaVersionRequiresExactIntegerToken() throws {
        let source = try XCTUnwrap(String(data: fixture(), encoding: .utf8))
        for value in ["0", "2", "1.0", "1e0", "true", "\"1\"", "null"] {
            let data = Data(source.replacingOccurrences(of: "\"schema_version\": 1", with: "\"schema_version\": \(value)").utf8)
            XCTAssertThrowsError(try FastEndCommand.decodeJSON(data), value)
        }
    }

    func testDuplicateObjectKeysAreRejectedAtEveryContractLevel() throws {
        let source = try XCTUnwrap(String(data: fixture(), encoding: .utf8))
        let mutations: [(String, String)] = [
            ("\"type\": \"fast.end\"", "\"type\": \"fast.end\", \"type\": \"fast.start\""),
            ("\"type\": \"fast.end\"", "\"type\": \"fast.start\", \"type\": \"fast.end\""),
            ("\"type\": \"fast.end\"", "\"type\": \"fast.end\", \"\\u0074ype\": \"fast.end\""),
            ("\"schema_version\": 1", "\"schema_version\": 1, \"schema_version\": 1.0"),
            ("\"revision\": 4", "\"revision\": 4, \"revision\": 1.0"),
            ("\"revision\": 4", "\"\\u0072evision\": 4, \"revision\": 4"),
            ("\"end_reason\": \"choseToEat\"", "\"end_reason\": \"choseToEat\", \"end_reason\": \"other\""),
            ("\"end_reason\": \"choseToEat\"", "\"end_reason\": \"choseToEat\", \"\\u0065nd_reason\": null"),
            ("\"device_id\": \"d9c44985-2825-49d8-92c1-eac60c19e09e\"",
             "\"device_id\": \"d9c44985-2825-49d8-92c1-eac60c19e09e\", \"device_id\": \"bad\"")
        ]
        for (original, duplicate) in mutations {
            let mutated = source.replacingOccurrences(of: original, with: duplicate)
            XCTAssertNotEqual(mutated, source)
            XCTAssertThrowsError(try FastEndCommand.decodeJSON(Data(mutated.utf8))) { error in
                XCTAssertFalse(String(describing: error).contains("d9c44985"), "Diagnostics must not echo data")
            }
        }
    }

    func testTrailingCommaAndExcessiveNestingFailClosed() throws {
        let source = try XCTUnwrap(String(data: fixture(), encoding: .utf8)).trimmingCharacters(in: .whitespacesAndNewlines)
        let trailingComma = String(source.dropLast()) + ",}"
        XCTAssertThrowsError(try FastEndCommand.decodeJSON(Data(trailingComma.utf8)))
        let nestedValue = String(repeating: "[", count: 66) + "0" + String(repeating: "]", count: 66)
        let deeplyNested = source.replacingOccurrences(of: "\"type\": \"fast.end\"", with: "\"type\": \(nestedValue)")
        XCTAssertThrowsError(try FastEndCommand.decodeJSON(Data(deeplyNested.utf8)))
    }

    func testScannerComparesDecodedUnicodeScalarsExactly() throws {
        var distinct = UniqueKeyScanner(Data("{\"é\":1,\"e\\u0301\":2}".utf8))
        XCTAssertNoThrow(try distinct.validate())
        var duplicate = UniqueKeyScanner(Data("{\"é\":1,\"\\u00e9\":2}".utf8))
        XCTAssertThrowsError(try duplicate.validate())
        let source = try XCTUnwrap(String(data: fixture(), encoding: .utf8))
        let unknownKeys = source.replacingOccurrences(of: "\"type\": \"fast.end\"",
                                                       with: "\"type\": \"fast.end\", \"é\": 1, \"e\\u0301\": 2")
        XCTAssertThrowsError(try FastEndCommand.decodeJSON(Data(unknownKeys.utf8)))
    }

    func testScannerDepthCountsRootAtZeroAndEveryChildValue() throws {
        let valid = String(repeating: "[", count: 64) + "0" + String(repeating: "]", count: 64)
        let invalid = String(repeating: "[", count: 65) + "0" + String(repeating: "]", count: 65)
        var atLimit = UniqueKeyScanner(Data(valid.utf8))
        var beyondLimit = UniqueKeyScanner(Data(invalid.utf8))
        XCTAssertNoThrow(try atLimit.validate())
        XCTAssertThrowsError(try beyondLimit.validate())
    }

    func testRejectedWireDataNeverAppearsInErrorDescriptions() throws {
        let secret = "SECRET_CANARY"
        let source = try XCTUnwrap(String(data: fixture(), encoding: .utf8))
        let invalidInputs = [
            source.replacingOccurrences(of: "choseToEat", with: secret),
            source.replacingOccurrences(of: "fast.end", with: secret),
            source.replacingOccurrences(of: "\"revision\": 4", with: "\"revision\": \"\(secret)\""),
            "{\"\(secret)\":\"unterminated",
            "{\"\(secret)\":1,\"\(secret)\":2}"
        ]
        for input in invalidInputs {
            XCTAssertThrowsError(try FastEndCommand.decodeJSON(Data(input.utf8))) { error in
                XCTAssertFalse(String(reflecting: error).contains(secret))
                XCTAssertFalse(String(describing: error).contains(secret))
            }
        }
        var invalidKey = UniqueKeyScanner(Data("{\"\(secret)\\uZZZZ\":0}".utf8))
        XCTAssertThrowsError(try invalidKey.validate()) { error in
            XCTAssertFalse(String(reflecting: error).contains(secret))
        }
        let invalidReason = Data("\"\(secret)\"".utf8)
        XCTAssertThrowsError(try JSONDecoder().decode(FastEndReason.self, from: invalidReason)) { error in
            XCTAssertFalse(String(reflecting: error).contains(secret))
        }
        let invalidPayload = Data("{\"end_at\":\"2026-11-14T16:00:00.000Z\",\"end_reason\":\"\(secret)\"}".utf8)
        XCTAssertThrowsError(try JSONDecoder().decode(FastEndPayload.self, from: invalidPayload)) { error in
            XCTAssertFalse(String(reflecting: error).contains(secret))
        }
    }

    func testUnknownMissingAndInvalidFieldsRejected() throws {
        let fixtureObject = try XCTUnwrap(JSONSerialization.jsonObject(with: fixture()) as? [String: Any])
        func rejected(_ mutate: (inout [String: Any]) -> Void, file: StaticString = #filePath, line: UInt = #line) throws {
            var object = fixtureObject
            mutate(&object)
            let data = try JSONSerialization.data(withJSONObject: object)
            XCTAssertThrowsError(try FastEndCommand.decodeJSON(data), file: file, line: line)
        }
        for key in ["command_id", "device_id", "account_generation", "type", "aggregate_type", "aggregate_id",
                    "schema_version", "occurred_at", "precondition", "payload"] {
            try rejected { $0.removeValue(forKey: key) }
        }
        try rejected { $0["extra"] = "unexpected" }
        try rejected { $0["type"] = "fast.start" }
        try rejected { $0["aggregate_type"] = "meal" }
        try rejected { $0["account_generation"] = "not-a-uuid" }
        try rejected { $0["command_id"] = "3E1471AA-CE01-4DF8-B3D0-EA80BE764925" }
        try rejected { $0["occurred_at"] = "2026-11-14T16:00:00Z" }
        try rejected { $0["payload"] = ["end_at": "2026-11-14T16:00:00.000Z", "end_reason": "unreviewed"] }
        try rejected { $0["payload"] = ["end_at": "2026-11-14T16:00:00.000Z", "end_reason": "goal", "extra": 0] }
        try rejected { $0["payload"] = ["end_reason": "goal"] }
        try rejected { $0["precondition"] = ["kind": "revision", "revision": 4, "command_id": "e87b6772-36cc-43be-9a21-487b88090567"] }
        try rejected { $0["precondition"] = ["kind": "after_command", "command_id": "bad"] }
        try rejected { $0["precondition"] = ["kind": "unknown"] }
    }

    func testAllSpecifiedReasonsAndDistinctAccountGeneration() throws {
        let object = try XCTUnwrap(JSONSerialization.jsonObject(with: fixture()) as? [String: Any])
        for reason in ["goal", "choseToEat", "wellbeing", "correction", "other"] {
            var candidate = object
            candidate["payload"] = ["end_at": "2026-11-14T16:00:00.000Z", "end_reason": reason]
            XCTAssertNoThrow(try FastEndCommand.decodeJSON(JSONSerialization.data(withJSONObject: candidate)))
        }
        let uuid = try XCTUnwrap(UUID(uuidString: "7b3ed4aa-83a4-4fb2-9baa-518dcf391b15"))
        let generation = try XCTUnwrap(AccountGeneration(rawValue: uuid))
        let workspace = try XCTUnwrap(WorkspaceID(rawValue: uuid))
        XCTAssertNotEqual(AnyHashable(generation), AnyHashable(workspace))
    }
}
