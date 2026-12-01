import XCTest
import DomainTypes
@testable import FastingCorrectionFeature

final class CivilDisplayTests: XCTestCase {
    func testPreservesExactNegativeEpochFractionAndSubminuteOffset() throws {
        let instant = try XCTUnwrap(Instant(millisecondsSince1970: -1))
        let draft = try XCTUnwrap(CivilDraft.from(instant, zone: "UTC"))
        XCTAssertEqual(draft.second, 59)
        XCTAssertEqual(draft.millisecond, 999)
        XCTAssertEqual(draft.civil?.year, 1969)
        XCTAssertEqual(offsetText(19_332), "UTC+05:22:12")
        XCTAssertEqual(offsetText(-12_600), "UTC−03:30")
    }
    func testUnsupportedZoneAndYearFailClosed() throws {
        let old = try XCTUnwrap(Instant(millisecondsSince1970: -6_000_000_000_000))
        XCTAssertNil(CivilDraft.from(old, zone: "UTC"))
        XCTAssertNil(CivilDraft.from(try XCTUnwrap(Instant(millisecondsSince1970: 0)), zone: "Not/AZone"))
    }
}
