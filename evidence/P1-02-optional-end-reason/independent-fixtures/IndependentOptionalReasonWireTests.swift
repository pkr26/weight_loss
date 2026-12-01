import Foundation
import XCTest
@testable import DomainTypes

final class IndependentOptionalReasonWireTests: XCTestCase {
    private func fixture(_ name: String) throws -> Data {
        try Data(contentsOf: XCTUnwrap(Bundle.module.url(forResource: name, withExtension: "json", subdirectory: "Fixtures")))
    }
    private func object(_ name: String = "fast-end") throws -> [String: Any] {
        try XCTUnwrap(JSONSerialization.jsonObject(with: fixture(name)) as? [String: Any])
    }
    private func payloadVariant(reason: Any? = nil, includeReason: Bool = false, extra: Bool = false, removeEnd: Bool = false) throws -> Data {
        var root = try object(), payload = try XCTUnwrap(root["payload"] as? [String: Any])
        payload.removeValue(forKey: "end_reason")
        if includeReason { payload["end_reason"] = reason ?? NSNull() }
        if extra { payload["synthetic_extra"] = 1 }
        if removeEnd { payload.removeValue(forKey: "end_at") }
        root["payload"] = payload
        return try JSONSerialization.data(withJSONObject: root, options: [.sortedKeys])
    }

    func testAbsentReasonAndOldFixturesRoundTripWithoutInventingReason() throws {
        let old = try fixture("fast-end"), oldRetry = try fixture("fast-end-identical-retry")
        let omitted = try fixture("fast-end-no-reason"), omittedRetry = try fixture("fast-end-no-reason-identical-retry")
        XCTAssertEqual(old, oldRetry); XCTAssertEqual(omitted, omittedRetry)
        let oldCommand = try FastEndCommand.decodeJSON(old), retryCommand = try FastEndCommand.decodeJSON(oldRetry)
        let noReason = try FastEndCommand.decodeJSON(omitted), noReasonRetry = try FastEndCommand.decodeJSON(omittedRetry)
        XCTAssertEqual(oldCommand, retryCommand); XCTAssertEqual(oldCommand.payload.endReason, .choseToEat)
        XCTAssertEqual(noReason, noReasonRetry); XCTAssertNil(noReason.payload.endReason)
        XCTAssertNotEqual(noReason.commandID, oldCommand.commandID)
        let encoded = try JSONEncoder().encode(noReason)
        let encodedRoot = try XCTUnwrap(JSONSerialization.jsonObject(with: encoded) as? [String: Any])
        let encodedPayload = try XCTUnwrap(encodedRoot["payload"] as? [String: Any])
        XCTAssertEqual(Set(encodedPayload.keys), ["end_at"])
        XCTAssertEqual(try FastEndCommand.decodeJSON(encoded), noReason)
        let dependency = try FastEndCommand.decodeJSON(fixture("fast-end-local-dependency"))
        XCTAssertEqual(dependency.payload.endReason, .choseToEat)
    }

    func testAllPriorReasonsAcceptedAndInvalidOrNullRejected() throws {
        let absent = try FastEndCommand.decodeJSON(payloadVariant())
        XCTAssertNil(absent.payload.endReason)
        for name in ["goal", "choseToEat", "wellbeing", "correction", "other"] {
            let value = try FastEndCommand.decodeJSON(payloadVariant(reason: name, includeReason: true))
            XCTAssertEqual(value.payload.endReason, FastEndReason(rawValue: name))
        }
        let bad: [Any] = [NSNull(), "", "Goal", "SYNTHETIC_UNREVIEWED_REASON", true, 7, [], [:]]
        for value in bad {
            XCTAssertThrowsError(try FastEndCommand.decodeJSON(payloadVariant(reason: value, includeReason: true))) { error in
                XCTAssertFalse(String(reflecting: error).contains("SYNTHETIC_UNREVIEWED_REASON"))
            }
        }
        XCTAssertThrowsError(try FastEndCommand.decodeJSON(payloadVariant(extra: true)))
        XCTAssertThrowsError(try FastEndCommand.decodeJSON(payloadVariant(removeEnd: true)))
    }

    func testPayloadDecoderDistinguishesAbsentFromNullAndRejectsExtraKeys() throws {
        let absent = Data("{\"end_at\":\"2026-11-14T16:00:00.000Z\"}".utf8)
        let null = Data("{\"end_at\":\"2026-11-14T16:00:00.000Z\",\"end_reason\":null}".utf8)
        let extra = Data("{\"end_at\":\"2026-11-14T16:00:00.000Z\",\"extra\":1}".utf8)
        XCTAssertNil(try JSONDecoder().decode(FastEndPayload.self, from: absent).endReason)
        XCTAssertThrowsError(try JSONDecoder().decode(FastEndPayload.self, from: null))
        XCTAssertThrowsError(try JSONDecoder().decode(FastEndPayload.self, from: extra))
    }

    func testStrictDuplicateEscapesAndNumericTokensRemainRejected() throws {
        let raw = try XCTUnwrap(String(data: fixture("fast-end"), encoding: .utf8))
        let reason = "\"end_reason\": \"choseToEat\""
        let schemaVersion = "\"schema_version\": 1"
        let revision = "\"revision\": 4"
        XCTAssertTrue(raw.contains(reason)); XCTAssertTrue(raw.contains(schemaVersion)); XCTAssertTrue(raw.contains(revision))
        let cases = [
            raw.replacingOccurrences(of: reason, with: "\"end_reason\": null, \"\\u0065nd_reason\": \"goal\""),
            raw.replacingOccurrences(of: reason, with: "\"end_reason\": \"goal\", \"end_reason\": \"goal\""),
            raw.replacingOccurrences(of: schemaVersion, with: "\"schema_version\": 1.0"),
            raw.replacingOccurrences(of: revision, with: "\"revision\": 4e0")
        ]
        for candidate in cases { XCTAssertThrowsError(try FastEndCommand.decodeJSON(Data(candidate.utf8))) }
    }
}
