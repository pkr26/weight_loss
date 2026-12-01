import DomainTypes
@testable import FastingDomain
import Foundation
import XCTest

final class LocalCivilTimeResolutionTests: XCTestCase {
    private func civil(_ year: Int, _ month: Int, _ day: Int, _ hour: Int, _ minute: Int, _ second: Int = 0, _ ms: Int = 0) throws -> LocalCivilTime {
        try LocalCivilTime(year: year, month: month, day: day, hour: hour, minute: minute, second: second, millisecond: ms)
    }
    private func instant(_ value: String) throws -> Instant {
        try JSONDecoder().decode(Instant.self, from: JSONEncoder().encode(value))
    }
    private func confirmed(_ result: LocalCivilTimeResolution, offset: Int) throws -> Instant {
        let selected = try result.selecting(utcOffsetSeconds: offset)
        XCTAssertEqual(selected.civilTime, result.civilTime); XCTAssertEqual(selected.timeZoneIdentifier, result.timeZoneIdentifier)
        XCTAssertEqual(selected.utcOffsetSeconds, offset)
        return try selected.confirmedInstant(for: result.civilTime, timeZoneIdentifier: result.timeZoneIdentifier)
    }
    func testUTCRequiresExplicitChoiceAndPreservesMilliseconds() throws {
        let input = try civil(2026, 11, 30, 12, 34, 56, 789)
        let result = try LocalCivilTimeResolver.resolve(input, timeZoneIdentifier: "UTC")
        XCTAssertEqual(result.candidates.map(\.utcOffsetSeconds), [0]); XCTAssertTrue(result.hasSupportedOccurrence)
        XCTAssertFalse(result.timeZoneDataVersion.isEmpty)
        XCTAssertEqual(try confirmed(result, offset: 0), try instant("2026-11-30T12:34:56.789Z"))
        XCTAssertThrowsError(try result.selecting(utcOffsetSeconds: 1)) { XCTAssertEqual($0 as? LocalCivilTimeError, .invalidSelection) }
        for offset in [-90_000, 93_600] {
            XCTAssertThrowsError(try result.selecting(utcOffsetSeconds: offset)) { XCTAssertEqual($0 as? LocalCivilTimeError, .unsupportedOffset) }
        }
    }
    func testSpringGapIsNotNormalizedAndBoundaryInstantsRoundTrip() throws {
        let gap = try LocalCivilTimeResolver.resolve(civil(2026, 3, 8, 2, 30), timeZoneIdentifier: "America/New_York")
        XCTAssertFalse(gap.hasSupportedOccurrence); XCTAssertTrue(gap.candidates.isEmpty)
        XCTAssertThrowsError(try gap.selecting(utcOffsetSeconds: -18_000)) { XCTAssertEqual($0 as? LocalCivilTimeError, .invalidSelection) }
        let before = try LocalCivilTimeResolver.resolve(civil(2026, 3, 8, 1, 59, 59, 999), timeZoneIdentifier: "America/New_York")
        let after = try LocalCivilTimeResolver.resolve(civil(2026, 3, 8, 3, 0, 0, 0), timeZoneIdentifier: "America/New_York")
        XCTAssertEqual(try confirmed(before, offset: -18_000), try instant("2026-03-08T06:59:59.999Z"))
        XCTAssertEqual(try confirmed(after, offset: -14_400), try instant("2026-03-08T07:00:00.000Z"))
    }
    func testFallFoldRequiresExplicitChoiceForBothOccurrences() throws {
        let result = try LocalCivilTimeResolver.resolve(civil(2026, 11, 1, 1, 30, 0, 123), timeZoneIdentifier: "America/New_York")
        XCTAssertEqual(result.candidates.map(\.utcOffsetSeconds), [-14_400, -18_000])
        XCTAssertEqual(try confirmed(result, offset: -14_400), try instant("2026-11-01T05:30:00.123Z"))
        XCTAssertEqual(try confirmed(result, offset: -18_000), try instant("2026-11-01T06:30:00.123Z"))
    }
    func testLordHoweHalfHourFoldAndGap() throws {
        let fold = try LocalCivilTimeResolver.resolve(civil(2026, 4, 5, 1, 45, 0, 314), timeZoneIdentifier: "Australia/Lord_Howe")
        XCTAssertEqual(fold.candidates.map(\.utcOffsetSeconds), [39_600, 37_800])
        XCTAssertEqual(try confirmed(fold, offset: 39_600), try instant("2026-04-04T14:45:00.314Z"))
        XCTAssertEqual(try confirmed(fold, offset: 37_800), try instant("2026-04-04T15:15:00.314Z"))
        let gap = try LocalCivilTimeResolver.resolve(civil(2026, 10, 4, 2, 15), timeZoneIdentifier: "Australia/Lord_Howe")
        XCTAssertFalse(gap.hasSupportedOccurrence)
    }
    func testHistoricalSecondOffsetsAndDateLineSkip() throws {
        let kathmandu = try LocalCivilTimeResolver.resolve(civil(1900, 1, 1, 12, 0, 0, 123), timeZoneIdentifier: "Asia/Kathmandu")
        XCTAssertEqual(kathmandu.candidates.map(\.utcOffsetSeconds), [20_476])
        XCTAssertEqual(try confirmed(kathmandu, offset: 20_476), try instant("1900-01-01T06:18:44.123Z"))
        let monrovia = try LocalCivilTimeResolver.resolve(civil(1971, 1, 1, 12, 0), timeZoneIdentifier: "Africa/Monrovia")
        XCTAssertEqual(monrovia.candidates.map(\.utcOffsetSeconds), [-2_670])
        XCTAssertEqual(try confirmed(monrovia, offset: -2_670), try instant("1971-01-01T12:44:30.000Z"))
        let skip = try LocalCivilTimeResolver.resolve(civil(2011, 12, 30, 12, 0), timeZoneIdentifier: "Pacific/Apia")
        XCTAssertFalse(skip.hasSupportedOccurrence)
        let next = try LocalCivilTimeResolver.resolve(civil(2011, 12, 31, 0, 15), timeZoneIdentifier: "Pacific/Apia")
        XCTAssertEqual(try confirmed(next, offset: 50_400), try instant("2011-12-30T10:15:00.000Z"))
    }
    func testInvalidAndUnsupportedCivilFieldsAndUnknownZoneFail() throws {
        for year in [1799, 2101] {
            XCTAssertThrowsError(try civil(year, 1, 1, 0, 0)) { XCTAssertEqual($0 as? LocalCivilTimeError, .unsupportedYear) }
        }
        for fields in [(1900, 2, 29, 0, 0, 0, 0), (2026, 4, 31, 0, 0, 0, 0), (2026, 1, 1, 24, 0, 0, 0),
                       (2026, 1, 1, 0, 60, 0, 0), (2026, 1, 1, 0, 0, 60, 0), (2026, 1, 1, 0, 0, 0, 1_000)] {
            XCTAssertThrowsError(try civil(fields.0, fields.1, fields.2, fields.3, fields.4, fields.5, fields.6)) {
                XCTAssertEqual($0 as? LocalCivilTimeError, .invalidCivilTime)
            }
        }
        XCTAssertNoThrow(try civil(2000, 2, 29, 0, 0))
        let firstYear = try LocalCivilTimeResolver.resolve(civil(1800, 1, 1, 0, 0), timeZoneIdentifier: "UTC")
        let lastYear = try LocalCivilTimeResolver.resolve(civil(2100, 12, 31, 23, 59, 59, 999), timeZoneIdentifier: "UTC")
        XCTAssertEqual(try confirmed(firstYear, offset: 0), try instant("1800-01-01T00:00:00.000Z"))
        XCTAssertEqual(try confirmed(lastYear, offset: 0), try instant("2100-12-31T23:59:59.999Z"))
        XCTAssertThrowsError(try LocalCivilTimeResolver.resolve(civil(2026, 1, 1, 0, 0), timeZoneIdentifier: "Not/A_Zone")) {
            XCTAssertEqual($0 as? LocalCivilTimeError, .unknownTimeZone)
        }
    }
    func testStaleInputZoneVersionAndOfferedChoicesFailClosed() throws {
        let input = try civil(2026, 11, 1, 1, 30)
        let result = try LocalCivilTimeResolver.resolve(input, timeZoneIdentifier: "America/New_York")
        let selection = try result.selecting(utcOffsetSeconds: -14_400)
        XCTAssertThrowsError(try selection.confirmedInstant(for: civil(2026, 11, 1, 1, 31), timeZoneIdentifier: "America/New_York")) {
            XCTAssertEqual($0 as? LocalCivilTimeError, .selectionDoesNotMatchInput)
        }
        XCTAssertThrowsError(try selection.confirmedInstant(for: input, timeZoneIdentifier: "America/Toronto")) {
            XCTAssertEqual($0 as? LocalCivilTimeError, .selectionDoesNotMatchInput)
        }
        let candidate = try XCTUnwrap(result.candidates.first)
        let staleVersion = LocalCivilTimeSelection(civilTime: input, zone: result.timeZoneIdentifier, version: "synthetic-old-version",
                                                   candidate: candidate, offered: result.candidates)
        XCTAssertThrowsError(try staleVersion.confirmedInstant(for: input, timeZoneIdentifier: result.timeZoneIdentifier)) {
            XCTAssertEqual($0 as? LocalCivilTimeError, .timeZoneRulesChanged)
        }
        let staleChoices = LocalCivilTimeSelection(civilTime: input, zone: result.timeZoneIdentifier, version: result.timeZoneDataVersion,
                                                   candidate: candidate, offered: [candidate])
        XCTAssertThrowsError(try staleChoices.confirmedInstant(for: input, timeZoneIdentifier: result.timeZoneIdentifier)) {
            XCTAssertEqual($0 as? LocalCivilTimeError, .timeZoneRulesChanged)
        }
    }
}
