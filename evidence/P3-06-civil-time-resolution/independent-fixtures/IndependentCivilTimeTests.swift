import XCTest
import Foundation
import FastingDomain
import DomainTypes

final class IndependentCivilTimeTests: XCTestCase {
    func testIndependentZoneInfoOracleAndExplicitSelection() throws {
        let fixtures: [(String, Int, Int, Int, Int, Int, Int, Int, [(Int64, Int)])] = [
            ("America/New_York", 2024, 3, 10, 2, 30, 0, 789, []),
            ("America/New_York", 2024, 11, 3, 1, 30, 0, 789, [(1730611800789, -14400), (1730615400789, -18000)]),
            ("America/New_York", 2024, 1, 15, 12, 34, 56, 789, [(1705340096789, -18000)]),
            ("Australia/Lord_Howe", 2024, 10, 6, 2, 15, 0, 23, []),
            ("Australia/Lord_Howe", 2024, 4, 7, 1, 45, 0, 789, [(1712414700789, 39600), (1712416500789, 37800)]),
            ("Pacific/Apia", 2011, 12, 30, 12, 0, 0, 999, []),
            ("Pacific/Apia", 2011, 12, 29, 12, 0, 0, 456, [(1325196000456, -36000)]),
            ("Pacific/Apia", 2011, 12, 31, 12, 0, 0, 456, [(1325282400456, 50400)]),
            ("Asia/Kathmandu", 2024, 7, 1, 12, 0, 0, 321, [(1719814500321, 20700)]),
            ("Asia/Kolkata", 1900, 1, 1, 12, 0, 0, 987, [(-2208964869013, 19270)]),
            ("Africa/Monrovia", 1900, 1, 1, 12, 0, 0, 987, [(-2208943011013, -2588)]),
            ("Europe/Dublin", 2024, 7, 1, 12, 0, 0, 321, [(1719831600321, 3600)]),
            ("Asia/Kolkata", 2024, 7, 1, 12, 0, 0, 321, [(1719815400321, 19800)]),
            ("UTC", 2000, 2, 29, 23, 59, 59, 999, [(951868799999, 0)]),
            ("UTC", 1800, 1, 1, 0, 0, 0, 0, [(-5364662400000, 0)]),
            ("UTC", 2100, 12, 31, 23, 59, 59, 999, [(4133980799999, 0)]),
        ]
        for (zone, year, month, day, hour, minute, second, ms, expected) in fixtures {
            let wall = try LocalCivilTime(year: year, month: month, day: day, hour: hour, minute: minute, second: second, millisecond: ms)
            let result = try LocalCivilTimeResolver.resolve(wall, timeZoneIdentifier: zone)
            XCTAssertEqual(result.timeZoneIdentifier, zone)
            XCTAssertEqual(result.civilTime, wall)
            XCTAssertFalse(result.timeZoneDataVersion.isEmpty)
            XCTAssertEqual(result.hasSupportedOccurrence, !expected.isEmpty)
            XCTAssertEqual(result.candidates.map { $0.utcOffsetSeconds }, expected.map { $0.1 }, "\(zone) \(year)-\(month)-\(day)")
            for candidate in result.candidates {
                let selected = try result.selecting(utcOffsetSeconds: candidate.utcOffsetSeconds)
                let instant = try selected.confirmedInstant(for: wall, timeZoneIdentifier: zone)
                XCTAssertEqual(instant.millisecondsSince1970, expected.first { $0.1 == candidate.utcOffsetSeconds }?.0)
                XCTAssertEqual(selected.utcOffsetSeconds, candidate.utcOffsetSeconds)
                XCTAssertEqual(selected.civilTime, wall)
                XCTAssertEqual(selected.timeZoneIdentifier, zone)
                XCTAssertEqual(selected.timeZoneDataVersion, result.timeZoneDataVersion)
            }
            XCTAssertThrowsError(try result.selecting(utcOffsetSeconds: 93599)) { XCTAssertEqual($0 as? LocalCivilTimeError, .invalidSelection) }
            XCTAssertThrowsError(try result.selecting(utcOffsetSeconds: -90000)) { XCTAssertEqual($0 as? LocalCivilTimeError, .unsupportedOffset) }
            XCTAssertThrowsError(try result.selecting(utcOffsetSeconds: 93600)) { XCTAssertEqual($0 as? LocalCivilTimeError, .unsupportedOffset) }
        }
    }

    func testInvalidGregorianFieldsAndYears() throws {
        func civil(_ y: Int, _ m: Int, _ d: Int, _ h: Int = 0, _ min: Int = 0, _ sec: Int = 0, _ ms: Int = 0) throws -> LocalCivilTime {
            try LocalCivilTime(year: y, month: m, day: d, hour: h, minute: min, second: sec, millisecond: ms)
        }
        for year in [1799, 2101, Int.min, Int.max] {
            XCTAssertThrowsError(try civil(year, 1, 1)) { XCTAssertEqual($0 as? LocalCivilTimeError, .unsupportedYear) }
        }
        let invalid = [(1900,2,29,0,0,0,0), (2100,2,29,0,0,0,0), (2024,2,30,0,0,0,0), (2024,0,1,0,0,0,0), (2024,13,1,0,0,0,0), (2024,1,0,0,0,0,0), (2024,1,1,24,0,0,0), (2024,1,1,0,60,0,0), (2024,1,1,0,0,60,0), (2024,1,1,0,0,0,-1), (2024,1,1,0,0,0,1000)]
        for (y,m,d,h,minute,s,ms) in invalid {
            XCTAssertThrowsError(try civil(y,m,d,h,minute,s,ms)) { XCTAssertEqual($0 as? LocalCivilTimeError, .invalidCivilTime) }
        }
        XCTAssertNoThrow(try civil(2000, 2, 29))
        XCTAssertThrowsError(try LocalCivilTimeResolver.resolve(civil(2024, 1, 1), timeZoneIdentifier: "Not/AReal_Zone")) { XCTAssertEqual($0 as? LocalCivilTimeError, .unknownTimeZone) }
    }

    func testEqualAbbreviationsAndZoneIdentity() throws {
        let date = Date(timeIntervalSince1970: 1719831600)
        let a = try XCTUnwrap(TimeZone(identifier: "Europe/Dublin"))
        let b = try XCTUnwrap(TimeZone(identifier: "Asia/Kolkata"))
        // Abbreviations may differ by ICU version; zone identifiers always remain distinct.
        print("CIVIL_ABBREVIATIONS Dublin=\(a.abbreviation(for: date) ?? "nil") Kolkata=\(b.abbreviation(for: date) ?? "nil")")
        let wall = try LocalCivilTime(year: 2024, month: 7, day: 1, hour: 12, minute: 0, second: 0, millisecond: 321)
        let d = try LocalCivilTimeResolver.resolve(wall, timeZoneIdentifier: a.identifier)
        let k = try LocalCivilTimeResolver.resolve(wall, timeZoneIdentifier: b.identifier)
        XCTAssertEqual(d.candidates.first?.utcOffsetSeconds, 3600)
        XCTAssertEqual(k.candidates.first?.utcOffsetSeconds, 19800)
        let di = try d.selecting(utcOffsetSeconds: 3600).confirmedInstant(for: wall, timeZoneIdentifier: a.identifier)
        let ki = try k.selecting(utcOffsetSeconds: 19800).confirmedInstant(for: wall, timeZoneIdentifier: b.identifier)
        XCTAssertNotEqual(di, ki)
        XCTAssertNotEqual(d.timeZoneIdentifier, k.timeZoneIdentifier)
    }

    func testSameAbbreviationDifferentOffset() throws {
        let instant = Date(timeIntervalSince1970: 1719831600)
        let first = try XCTUnwrap(TimeZone(identifier: "America/Argentina/Ushuaia"))
        let second = try XCTUnwrap(TimeZone(identifier: "America/Asuncion"))
        print("CIVIL_COLLISION first=\(first.abbreviation(for: instant) ?? "nil") second=\(second.abbreviation(for: instant) ?? "nil")")
        let wall = try LocalCivilTime(year: 2024, month: 7, day: 1, hour: 12, minute: 0, second: 0, millisecond: 456)
        let a = try LocalCivilTimeResolver.resolve(wall, timeZoneIdentifier: first.identifier)
        let b = try LocalCivilTimeResolver.resolve(wall, timeZoneIdentifier: second.identifier)
        XCTAssertEqual(a.candidates.map { $0.utcOffsetSeconds }, [-10800])
        XCTAssertEqual(b.candidates.map { $0.utcOffsetSeconds }, [-14400])
        XCTAssertNotEqual(a.timeZoneIdentifier, b.timeZoneIdentifier)
        let choice = try a.selecting(utcOffsetSeconds: -10800)
        XCTAssertThrowsError(try choice.confirmedInstant(for: wall, timeZoneIdentifier: second.identifier)) { XCTAssertEqual($0 as? LocalCivilTimeError, .selectionDoesNotMatchInput) }
    }

    func testRepeatedResolutionAndCost() throws {
        let wall = try LocalCivilTime(year: 2024, month: 11, day: 3, hour: 1, minute: 30, second: 0, millisecond: 789)
        let start = Date()
        let one = try LocalCivilTimeResolver.resolve(wall, timeZoneIdentifier: "America/New_York")
        let elapsed = Date().timeIntervalSince(start)
        let two = try LocalCivilTimeResolver.resolve(wall, timeZoneIdentifier: "America/New_York")
        XCTAssertEqual(one, two)
        let chosen = try one.selecting(utcOffsetSeconds: -14400)
        let changed = try LocalCivilTime(year: 2024, month: 11, day: 3, hour: 1, minute: 30, second: 0, millisecond: 790)
        XCTAssertThrowsError(try chosen.confirmedInstant(for: changed, timeZoneIdentifier: "America/New_York")) { XCTAssertEqual($0 as? LocalCivilTimeError, .selectionDoesNotMatchInput) }
        XCTAssertThrowsError(try chosen.confirmedInstant(for: wall, timeZoneIdentifier: "America/Detroit")) { XCTAssertEqual($0 as? LocalCivilTimeError, .selectionDoesNotMatchInput) }
        print("CIVIL_SINGLE_RESOLUTION_SECONDS=\(elapsed)")
    }
}
