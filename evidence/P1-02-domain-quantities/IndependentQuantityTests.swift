import Foundation
import XCTest
import DomainTypes

final class IndependentQuantityTests: XCTestCase {
    typealias Mass = Quantity<QuantityDimensions.BodyMass>
    func testTenThousandDecimalOracleCases() throws {
        let lines = try String(contentsOfFile: "/tmp/p1-quantity-independent.GI3Kfp/cases.tsv", encoding: .utf8).split(separator: "\n")
        XCTAssertEqual(lines.count, 10_000)
        let encoder = JSONEncoder(); let decoder = JSONDecoder()
        for line in lines {
            let columns = line.split(separator: "\t"); let input = String(columns[0]); let expected = String(columns[1])
            let quantity = try XCTUnwrap(Mass(decimalString: input), input)
            let object = try XCTUnwrap(JSONSerialization.jsonObject(with: encoder.encode(quantity)) as? [String: String])
            XCTAssertEqual(object["value"], expected, input)
            XCTAssertEqual(object["unit"], "kg")
            XCTAssertEqual(quantity.value, Decimal(string: expected, locale: Locale(identifier: "en_US_POSIX")))
            XCTAssertEqual(try decoder.decode(Mass.self, from: encoder.encode(quantity)), quantity)
        }
    }
    func testCrossUnitMatrixAndInvalidWireShapes() throws {
        let units = ["m", "1", "kcal", "g", "mL", "count", "count/min", "mmol/L", "s", "lb", "KG", ""]
        for unit in units {
            let json = try JSONSerialization.data(withJSONObject: ["value": "1.000000", "unit": unit])
            XCTAssertThrowsError(try JSONDecoder().decode(Mass.self, from: json), unit)
        }
        for json in ["{}", "{\"value\":\"1\"}", "{\"unit\":\"kg\"}", "{\"value\":null,\"unit\":\"kg\"}", "{\"value\":1.0,\"unit\":\"kg\"}", "{\"value\":\"1e0\",\"unit\":\"kg\"}", "{\"value\":\"100000000000000\",\"unit\":\"kg\"}", "{\"value\":\"-100000000000000\",\"unit\":\"kg\"}"] {
            XCTAssertThrowsError(try JSONDecoder().decode(Mass.self, from: Data(json.utf8)), json)
        }
    }
    func testOptionalMissingNullAndZero() throws {
        struct Sample: Decodable { let value: Quantity<QuantityDimensions.Steps>? }
        let decoder = JSONDecoder()
        let missing = try decoder.decode(Sample.self, from: Data("{}".utf8))
        let null = try decoder.decode(Sample.self, from: Data("{\"value\":null}".utf8))
        let zero = try decoder.decode(Sample.self, from: Data("{\"value\":{\"value\":\"0\",\"unit\":\"count\"}}".utf8))
        XCTAssertNil(missing.value); XCTAssertNil(null.value); XCTAssertNotNil(zero.value); XCTAssertEqual(zero.value?.value, Decimal.zero)
    }
    func testBothExtremesAndPrecision() throws {
        for value in ["99999999999999.999999", "-99999999999999.999999", "0.000001", "-0.000001"] {
            let quantity = try XCTUnwrap(Mass(decimalString: value)); let data = try JSONEncoder().encode(quantity)
            XCTAssertEqual(try JSONDecoder().decode(Mass.self, from: data), quantity)
        }
        for value in ["100000000000000", "-100000000000000", "0.0000001", "-0.0000001"] { XCTAssertNil(Mass(decimalString: value), value) }
    }
}
