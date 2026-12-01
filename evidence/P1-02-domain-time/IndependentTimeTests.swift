import Foundation
import XCTest
import DomainTypes

final class IndependentTimeTests: XCTestCase {
    func testEveryMonthBoundaryAgainstPythonGregorianOracle() throws {
        let path = "/tmp/p1-time-verified.2KB2Ni/dates.tsv"
        let rows = try String(contentsOfFile: path, encoding: .utf8).split(separator: "\n")
        XCTAssertEqual(rows.count, 239_976)
        let decoder = JSONDecoder(); let encoder = JSONEncoder()
        for row in rows {
            let fields = row.split(separator: "\t")
            let wire = String(fields[0]); let expected = try XCTUnwrap(Int64(fields[1]))
            let json = try encoder.encode(wire)
            let actual = try decoder.decode(Instant.self, from: json)
            XCTAssertEqual(actual.millisecondsSince1970, expected, wire)
            XCTAssertEqual(try decoder.decode(String.self, from: encoder.encode(actual)), wire)
            XCTAssertEqual(Instant(millisecondsSince1970: expected), actual)
        }
    }
    func testRealFixtureTimestampsAndInvalidWireValues() throws {
        let root = URL(fileURLWithPath: "/tmp/p1-time-verified.2KB2Ni/Contracts/v1/fixtures")
        let urls = try FileManager.default.contentsOfDirectory(at: root, includingPropertiesForKeys: nil)
        let regex = try NSRegularExpression(pattern: #"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$"#)
        var times: [String] = []
        func collect(_ node: Any) {
            if let dictionary = node as? [String: Any] { for value in dictionary.values { collect(value) } }
            else if let array = node as? [Any] { for value in array { collect(value) } }
            else if let string = node as? String, regex.firstMatch(in: string, range: NSRange(string.startIndex..., in: string)) != nil { times.append(string) }
        }
        for url in urls { collect(try JSONSerialization.jsonObject(with: Data(contentsOf: url))) }
        XCTAssertGreaterThan(times.count, 0)
        for value in times {
            let input = try JSONEncoder().encode(value)
            let decoded = try JSONDecoder().decode(Instant.self, from: input)
            XCTAssertEqual(try JSONEncoder().encode(decoded), input, value)
        }
        for invalid in ["2025-02-29T12:00:00.000Z", "2100-02-29T12:00:00.000Z", "2024-02-30T12:00:00.000Z", "2024-01-01T12:00:00.000z", "2024-01-01T12:00:00.000+00:00", "2024-01-01T12:00:00.0000Z"] {
            XCTAssertThrowsError(try JSONDecoder().decode(Instant.self, from: JSONEncoder().encode(invalid)), invalid)
        }
        for json in ["null", "42", "{}", "[]"] { XCTAssertThrowsError(try JSONDecoder().decode(Instant.self, from: Data(json.utf8))) }
    }
    func testNegativeFloorAndDeterministicClock() throws {
        struct FixedClock: Clock { let instant: Instant; func now() -> Instant { instant } }
        for (seconds, expected): (Double, Int64) in [(-1.0015, -1002), (-1.0005, -1001), (-0.0005, -1), (0.0005, 0), (0.0015, 1)] {
            XCTAssertEqual(Instant(date: Date(timeIntervalSince1970: seconds))?.millisecondsSince1970, expected)
        }
        let instant = try XCTUnwrap(Instant(millisecondsSince1970: -1))
        let clock: any Clock = FixedClock(instant: instant)
        XCTAssertEqual(clock.now(), instant)
    }
}
