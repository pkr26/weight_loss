import XCTest
import DomainTypes
import FastingDomain
@testable import FastingHistoryFeature

final class HistoryOrderingTests: XCTestCase {
    func testNewestFirstPreservesSuppliedValues() throws {
        let workspace = WorkspaceID(rawValue: UUID())!
        let first = Instant(millisecondsSince1970: 1_000)!, second = Instant(millisecondsSince1970: 2_000)!, now = Instant(millisecondsSince1970: 3_000)!
        let older = try FastingSession.start(id: RecordID(rawValue: UUID())!, workspaceID: workspace, at: first, observed: now).ending(at: second, observed: now)
        let newer = try FastingSession.start(id: RecordID(rawValue: UUID())!, workspaceID: workspace, at: second, observed: now)
        XCTAssertEqual(HistoryPresentation.ordered([older, newer]), [newer, older])
        XCTAssertEqual(HistoryPresentation.ordered([]), [])
    }
    func testDisplayPreservesNegativeEpochMillisecondsAndOffset() throws {
        let instant = Instant(millisecondsSince1970: -1)!
        let shown = try XCTUnwrap(HistoryPresentation.timestamp(instant, zone: "UTC", locale: Locale(identifier: "en_US")))
        XCTAssertTrue(shown.contains("23:59:59.999 UTC+00:00:00"))
        XCTAssertNil(HistoryPresentation.timestamp(instant, zone: "Invalid/Zone", locale: Locale(identifier: "en_US")))
        let buddhistPreference = try XCTUnwrap(HistoryPresentation.timestamp(instant, zone: "UTC", locale: Locale(identifier: "en_US@calendar=buddhist")))
        XCTAssertTrue(buddhistPreference.contains("1969"))
        XCTAssertFalse(buddhistPreference.contains("2512"))
    }
}
