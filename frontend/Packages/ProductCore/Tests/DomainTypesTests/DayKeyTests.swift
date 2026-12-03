import Foundation
import XCTest
@testable import DomainTypes

final class DayKeyTests: XCTestCase {
    func testCanonicalDateEncodingAndSortOrder() throws {
        let dates = ["0001-01-01", "1582-10-10", "1900-03-01", "2000-02-29", "9999-12-31"]
        let days = try dates.map { text in
            let data = Data("\"\(text)\"".utf8)
            let day = try JSONDecoder().decode(DayKey.self, from: data)
            XCTAssertEqual(day.rawValue, text)
            XCTAssertEqual(try JSONEncoder().encode(day), data)
            return day
        }
        XCTAssertEqual(days.reversed().sorted(), days)
    }

    func testInvalidDatesAndNoncanonicalStringsAreRejected() throws {
        for invalid in ["0000-01-01", "1900-02-29", "2100-02-29", "2026-04-31", "2026-01-00",
                        "2026-13-01", "10000-01-01", "2026-1-01", "2026/01/01", "２０２６-01-01",
                        " 2026-01-01", "2026-01-01\n", "2026-01-01T00:00:00.000Z"] {
            XCTAssertNil(DayKey(rawValue: invalid), invalid)
            let encoded = try JSONEncoder().encode(invalid)
            XCTAssertThrowsError(try JSONDecoder().decode(DayKey.self, from: encoded), invalid)
        }
    }

    func testExplicitReportingZoneUsesOffsetAtTheRecordedInstant() throws {
        let phoenix = try XCTUnwrap(TimeZone(identifier: "America/Phoenix"))
        let losAngeles = try XCTUnwrap(TimeZone(identifier: "America/Los_Angeles"))
        let first = try instant("2026-03-08T07:00:00.000Z")
        XCTAssertEqual(DayKey(containing: first, reportingTimeZone: phoenix)?.rawValue, "2026-03-08")
        XCTAssertEqual(DayKey(containing: first, reportingTimeZone: losAngeles)?.rawValue, "2026-03-07")

        let cases = [("2026-03-08T07:59:59.999Z", "2026-03-07"), ("2026-03-08T08:00:00.000Z", "2026-03-08"),
                     ("2026-03-09T06:59:59.999Z", "2026-03-08"), ("2026-03-09T07:00:00.000Z", "2026-03-09")]
        for (text, expected) in cases {
            XCTAssertEqual(DayKey(containing: try instant(text), reportingTimeZone: losAngeles)?.rawValue, expected)
        }
    }

    func testReportingOffsetCanCrossTheRepresentedEra() throws {
        let earlier = try XCTUnwrap(TimeZone(secondsFromGMT: -3_600))
        let later = try XCTUnwrap(TimeZone(secondsFromGMT: 3_600))
        let first = try instant("0001-01-01T00:00:00.000Z")
        let last = try instant("9999-12-31T23:59:59.999Z")
        XCTAssertNil(DayKey(containing: first, reportingTimeZone: earlier))
        XCTAssertNil(DayKey(containing: last, reportingTimeZone: later))
        XCTAssertEqual(DayKey(containing: first, reportingTimeZone: later)?.rawValue, "0001-01-01")
        XCTAssertEqual(DayKey(containing: last, reportingTimeZone: earlier)?.rawValue, "9999-12-31")
    }

    private func instant(_ text: String) throws -> Instant {
        try JSONDecoder().decode(Instant.self, from: Data("\"\(text)\"".utf8))
    }
}
