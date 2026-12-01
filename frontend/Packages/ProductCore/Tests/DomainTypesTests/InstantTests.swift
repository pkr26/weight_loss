import Foundation
import XCTest
@testable import DomainTypes

final class InstantTests: XCTestCase {
    func testCanonicalExamplesAndBoundariesRoundTrip() throws {
        let cases: [(String, Int64)] = [
            ("0001-01-01T00:00:00.000Z", -62_135_596_800_000),
            ("1969-12-31T23:59:59.999Z", -1),
            ("1970-01-01T00:00:00.000Z", 0),
            ("1970-01-01T00:00:00.001Z", 1),
            ("2000-02-29T12:34:56.789Z", 951_827_696_789),
            ("2026-11-14T16:00:00.000Z", 1_794_672_000_000),
            ("9999-12-31T23:59:59.999Z", 253_402_300_799_999)
        ]
        for (text, milliseconds) in cases {
            let data = Data("\"\(text)\"".utf8)
            let decoded = try JSONDecoder().decode(Instant.self, from: data)
            XCTAssertEqual(decoded.millisecondsSince1970, milliseconds, text)
            XCTAssertEqual(try JSONEncoder().encode(decoded), data, text)
        }
    }

    func testRejectsInvalidDatesAndNoncanonicalWireFormats() {
        let invalid = [
            "0000-01-01T00:00:00.000Z", "1900-02-29T00:00:00.000Z",
            "2026-04-31T00:00:00.000Z", "2026-00-01T00:00:00.000Z",
            "2026-01-01T24:00:00.000Z", "2026-01-01T00:60:00.000Z",
            "2026-01-01T00:00:60.000Z", "2026-01-01T00:00:00Z",
            "2026-01-01T00:00:00.00Z", "2026-01-01T00:00:00.0000Z",
            "2026-01-01T00:00:00.000+00:00", "2026-01-01t00:00:00.000z"
        ]
        for text in invalid {
            XCTAssertThrowsError(try JSONDecoder().decode(Instant.self, from: Data("\"\(text)\"".utf8)), text)
        }
    }

    func testDateConversionFloorsFractionalMillisecondsAndRejectsOutOfRange() throws {
        XCTAssertEqual(Instant(date: Date(timeIntervalSince1970: 0.0015))?.millisecondsSince1970, 1)
        XCTAssertEqual(Instant(date: Date(timeIntervalSince1970: -0.0005))?.millisecondsSince1970, -1)
        XCTAssertNil(Instant(millisecondsSince1970: Instant.minimumMillisecondsSince1970 - 1))
        XCTAssertNil(Instant(millisecondsSince1970: Instant.maximumMillisecondsSince1970 + 1))
        XCTAssertNil(Instant(date: Date(timeIntervalSince1970: .infinity)))
        XCTAssertNil(Instant(date: Date(timeIntervalSince1970: .nan)))
    }

    func testInjectedClockSuppliesDeterministicTime() throws {
        struct TestClock: Clock {
            let value: Instant
            func now() -> Instant { value }
        }
        let expected = try XCTUnwrap(Instant(millisecondsSince1970: -1))
        let clock: any Clock = TestClock(value: expected)
        XCTAssertEqual(clock.now(), expected)
        XCTAssertLessThan(expected, try XCTUnwrap(Instant(millisecondsSince1970: 0)))
    }
}
