import Foundation
import XCTest
@testable import DomainTypes

final class QuantityTests: XCTestCase {
    func testCanonicalUnitsRoundTripWithExactDecimals() throws {
        try check(QuantityDimensions.BodyMass.self, "kg")
        try check(QuantityDimensions.Length.self, "m")
        try check(QuantityDimensions.BodyFatFraction.self, "1")
        try check(QuantityDimensions.Energy.self, "kcal")
        try check(QuantityDimensions.NutrientMass.self, "g")
        try check(QuantityDimensions.WaterVolume.self, "mL")
        try check(QuantityDimensions.Steps.self, "count")
        try check(QuantityDimensions.HeartRate.self, "count/min")
        try check(QuantityDimensions.Concentration.self, "mmol/L")
        try check(QuantityDimensions.Duration.self, "s")
    }

    func testWrongAndUnknownUnitsAreRejected() {
        for unit in ["m", "lb", "KG", "unknown"] {
            let json = "{\"value\":\"72.350000\",\"unit\":\"\(unit)\"}"
            XCTAssertThrowsError(try JSONDecoder().decode(Quantity<QuantityDimensions.BodyMass>.self, from: Data(json.utf8)))
        }
    }

    func testDecimalBoundsNormalizationAndInvalidInput() throws {
        let cases: [(String, String)] = [
            ("72.35", "72.350000"), ("00072.350000", "72.350000"),
            ("-0.000000", "0.000000"), ("-0.000001", "-0.000001"),
            ("99999999999999.999999", "99999999999999.999999"),
            ("-99999999999999.999999", "-99999999999999.999999")
        ]
        for (input, expected) in cases {
            let value = try XCTUnwrap(Quantity<QuantityDimensions.BodyMass>(decimalString: input))
            let json = try JSONSerialization.jsonObject(with: JSONEncoder().encode(value)) as? [String: String]
            XCTAssertEqual(json?["value"], expected)
            XCTAssertEqual(value.value, Decimal(string: expected, locale: Locale(identifier: "en_US_POSIX")))
        }
        for input in ["", ".1", "1.", "+1", "1e2", "1,000", " 1", "1 ", "NaN", "Infinity", "1.0000001", "100000000000000", "１２"] {
            XCTAssertNil(Quantity<QuantityDimensions.BodyMass>(decimalString: input), input)
        }
    }

    func testMissingIsNotZeroAndWireValueMustBeAString() throws {
        struct Sample: Decodable { let quantity: Quantity<QuantityDimensions.Steps>? }
        let missing = try JSONDecoder().decode(Sample.self, from: Data("{}".utf8))
        let zero = try JSONDecoder().decode(Sample.self, from: Data("{\"quantity\":{\"value\":\"0\",\"unit\":\"count\"}}".utf8))
        XCTAssertNil(missing.quantity)
        XCTAssertEqual(zero.quantity?.value, Decimal.zero)
        let numericValue = Data("{\"value\":0,\"unit\":\"count\"}".utf8)
        XCTAssertThrowsError(try JSONDecoder().decode(Quantity<QuantityDimensions.Steps>.self, from: numericValue))
    }

    private func check<D: QuantityDimension>(_ dimension: D.Type, _ unit: String) throws {
        let json = Data("{\"value\":\"72.350000\",\"unit\":\"\(unit)\"}".utf8)
        let value = try JSONDecoder().decode(Quantity<D>.self, from: json)
        XCTAssertEqual(value.unit.rawValue, unit)
        let decoded = try JSONDecoder().decode(Quantity<D>.self, from: JSONEncoder().encode(value))
        XCTAssertEqual(decoded, value)
    }
}
