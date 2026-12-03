import Foundation
import XCTest
import DomainTypes

final class IndependentReportingDayTests: XCTestCase {
    func testQuarterHourReportingZoneFlipsExactlyAtLocalMidnight() throws {
        try check("Asia/Kathmandu", [
            ("2025-12-31T18:14:59.999Z", "2025-12-31"),
            ("2025-12-31T18:15:00.000Z", "2026-01-01")
        ])
    }

    func testHalfHourDaylightTransitionMovesTheNextLocalMidnight() throws {
        try check("Australia/Lord_Howe", [
            ("2024-10-05T13:29:59.999Z", "2024-10-05"),
            ("2024-10-05T13:30:00.000Z", "2024-10-06"),
            ("2024-10-05T15:29:59.999Z", "2024-10-06"),
            ("2024-10-05T15:30:00.000Z", "2024-10-06"),
            ("2024-10-06T12:59:59.999Z", "2024-10-06"),
            ("2024-10-06T13:00:00.000Z", "2024-10-07")
        ])
    }

    func testDateLineShiftSkipsADayInThisZone() throws {
        try check("Pacific/Apia", [
            ("2011-12-30T09:59:59.999Z", "2011-12-29"),
            ("2011-12-30T10:00:00.000Z", "2011-12-31")
        ])
        XCTAssertEqual(DayKey(rawValue: "2011-12-30")?.rawValue, "2011-12-30")
    }

    func testOppositeReportingZonesYieldDifferentSidesOfTwoDates() throws {
        let shared = "2024-06-24T11:00:00.000Z"
        try check("Pacific/Kiritimati", [(shared, "2024-06-25")])
        try check("Etc/GMT+12", [(shared, "2024-06-23")])
    }

    func testGregorianCalendarWorksBefore1582AndAtTheEraLimits() throws {
        try check("Etc/UTC", [
            ("0004-02-29T12:00:00.000Z", "0004-02-29"),
            ("1582-10-10T23:59:59.999Z", "1582-10-10")
        ])
        let lower = try XCTUnwrap(TimeZone(secondsFromGMT: -45 * 60))
        let upper = try XCTUnwrap(TimeZone(secondsFromGMT: 14 * 60 * 60))
        XCTAssertNil(DayKey(containing: try instant("0001-01-01T00:44:59.999Z"), reportingTimeZone: lower))
        XCTAssertEqual(DayKey(containing: try instant("0001-01-01T00:45:00.000Z"), reportingTimeZone: lower)?.rawValue,
                       "0001-01-01")
        XCTAssertEqual(DayKey(containing: try instant("9999-12-31T09:59:59.999Z"), reportingTimeZone: upper)?.rawValue,
                       "9999-12-31")
        XCTAssertNil(DayKey(containing: try instant("9999-12-31T10:00:00.000Z"), reportingTimeZone: upper))
    }

    func testJSONDecoderRejectsNonStringAndStringLookalikeDates() throws {
        let decoder = JSONDecoder()
        for json in ["null", "20000229", "{\"rawValue\":\"2000-02-29\"}", "\"2000−02−29\"", "\"2000-02-29\\t\""] {
            XCTAssertThrowsError(try decoder.decode(DayKey.self, from: Data(json.utf8)), json)
        }
    }

    private func check(_ zoneID: String, _ cases: [(String, String)],
                       file: StaticString = #filePath, line: UInt = #line) throws {
        let zone = try XCTUnwrap(TimeZone(identifier: zoneID), file: file, line: line)
        for (wireValue, expected) in cases {
            XCTAssertEqual(DayKey(containing: try instant(wireValue), reportingTimeZone: zone)?.rawValue,
                           expected, "\(zoneID) at \(wireValue)", file: file, line: line)
        }
    }

    private func instant(_ wireValue: String) throws -> Instant {
        try JSONDecoder().decode(Instant.self, from: JSONEncoder().encode(wireValue))
    }
}
