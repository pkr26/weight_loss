import DomainTypes
import Foundation
import HabitsDomain
import XCTest

final class IndependentManualWaterTests: XCTestCase {
    private typealias Water = Quantity<QuantityDimensions.WaterVolume>

    func testExactSignedDecimalAdditionAtCanonicalBoundsAndCancellation() throws {
        let high = try amount("99999999999999.999999")
        let low = try amount("-99999999999999.999999")
        let tiny = try amount("0.000001")
        let negativeTiny = try amount("-0.000001")
        let atBound = try amount("99999999999999.123456").adding(amount("0.876543"))
        XCTAssertEqual(atBound, high)
        XCTAssertNil(high.adding(tiny))
        XCTAssertNil(low.adding(negativeTiny))
        XCTAssertEqual(try high.adding(amount("-99999999999999.999998")), tiny)
        XCTAssertEqual(try low.adding(amount("99999999999999.999998")), negativeTiny)
        let cancelled = try XCTUnwrap(high.adding(low))
        XCTAssertEqual(cancelled, try amount("0"))
        let wire = try XCTUnwrap(JSONSerialization.jsonObject(with: JSONEncoder().encode(cancelled)) as? [String: String])
        XCTAssertEqual(wire, ["value": "0.000000", "unit": "mL"])

        let workspace = try id()
        let day = try key("2025-12-31")
        let utc = try zone("Etc/UTC")
        XCTAssertNil(ManualWaterAddition(id: try recordID(), workspaceID: workspace,
                                         occurredAt: try instant("2025-12-31T18:00:00.000Z"), eventTimeZone: utc,
                                         volume: cancelled, method: .quickAdd))
        XCTAssertNil(try ManualWaterHistory(workspaceID: workspace).recordedVolume(on: day, reportingTimeZone: utc))
    }

    func testFractionalReportingOffsetAndSkippedDayUseTheSuppliedZone() throws {
        let workspace = try id()
        let captured = try zone("Pacific/Kiritimati")
        let kathmandu = try zone("Asia/Kathmandu")
        let utc = try zone("Etc/UTC")
        let apia = try zone("Pacific/Apia")
        let end = try entry(workspace, "2025-12-31T18:14:59.999Z", captured, "0.000001")
        let start = try entry(workspace, "2025-12-31T18:15:00.000Z", captured, "0.000002")
        let history = try ManualWaterHistory(workspaceID: workspace, additions: [start, end])
        XCTAssertEqual(try history.recordedVolume(on: key("2025-12-31"), reportingTimeZone: kathmandu), try amount("0.000001"))
        XCTAssertEqual(try history.recordedVolume(on: key("2026-01-01"), reportingTimeZone: kathmandu), try amount("0.000002"))
        XCTAssertEqual(try history.recordedVolume(on: key("2025-12-31"), reportingTimeZone: utc), try amount("0.000003"))
        XCTAssertNil(try history.recordedVolume(on: key("2026-01-01"), reportingTimeZone: utc))
        XCTAssertEqual(history.additions, [start, end])

        let before = try entry(workspace, "2011-12-30T09:59:59.999Z", utc, "1")
        let after = try entry(workspace, "2011-12-30T10:00:00.000Z", utc, "2")
        let shifted = try ManualWaterHistory(workspaceID: workspace, additions: [before, after])
        XCTAssertNil(try shifted.recordedVolume(on: key("2011-12-30"), reportingTimeZone: apia))
        XCTAssertEqual(try shifted.recordedVolume(on: key("2011-12-29"), reportingTimeZone: apia), try amount("1"))
        XCTAssertEqual(try shifted.recordedVolume(on: key("2011-12-31"), reportingTimeZone: apia), try amount("2"))
    }

    func testDuplicateIdentityDoesNotMergeChangedAmountsAndForeignHistoryIsRefused() throws {
        let home = try id()
        let foreign = try id()
        let utc = try zone("Etc/UTC")
        let first = try entry(home, "2026-01-01T00:00:00.000Z", utc, "3")
        let changed = try XCTUnwrap(ManualWaterAddition(id: first.id, workspaceID: home,
                                                       occurredAt: instant("2026-01-01T01:00:00.000Z"),
                                                       eventTimeZone: utc, volume: amount("4"), method: .quickAdd))
        XCTAssertNotEqual(first, changed)
        XCTAssertThrowsError(try ManualWaterHistory(workspaceID: home, additions: [changed, first])) {
            XCTAssertEqual($0 as? ManualWaterHistoryError, .duplicateRecord)
        }
        let foreignEntry = try entry(foreign, "2026-01-01T00:00:00.000Z", utc, "3")
        XCTAssertThrowsError(try ManualWaterHistory(workspaceID: home, additions: [first, foreignEntry])) {
            XCTAssertEqual($0 as? ManualWaterHistoryError, .foreignWorkspace)
        }
    }

    func testOverflowDoesNotLeakIntoAnotherDate() throws {
        let workspace = try id()
        let utc = try zone("Etc/UTC")
        let a = try entry(workspace, "2026-01-01T00:00:00.000Z", utc, "99999999999999.999998")
        let b = try entry(workspace, "2026-01-01T12:00:00.000Z", utc, "0.000002")
        let next = try entry(workspace, "2026-01-02T00:00:00.000Z", utc, "0.000007")
        let history = try ManualWaterHistory(workspaceID: workspace, additions: [next, a, b])
        XCTAssertThrowsError(try history.recordedVolume(on: key("2026-01-01"), reportingTimeZone: utc)) {
            XCTAssertEqual($0 as? ManualWaterHistoryError, .totalOutOfRange)
        }
        XCTAssertEqual(try history.recordedVolume(on: key("2026-01-02"), reportingTimeZone: utc), try amount("0.000007"))
        XCTAssertNil(try history.recordedVolume(on: key("2026-01-03"), reportingTimeZone: utc))
    }

    private func id() throws -> WorkspaceID { try XCTUnwrap(WorkspaceID(rawValue: UUID())) }
    private func recordID() throws -> RecordID { try XCTUnwrap(RecordID(rawValue: UUID())) }
    private func zone(_ name: String) throws -> TimeZone { try XCTUnwrap(TimeZone(identifier: name)) }
    private func amount(_ text: String) throws -> Water { try XCTUnwrap(Water(decimalString: text)) }
    private func key(_ text: String) throws -> DayKey { try XCTUnwrap(DayKey(rawValue: text)) }

    private func instant(_ text: String) throws -> Instant {
        try JSONDecoder().decode(Instant.self, from: JSONEncoder().encode(text))
    }

    private func entry(_ workspace: WorkspaceID, _ time: String, _ eventZone: TimeZone, _ value: String) throws -> ManualWaterAddition {
        try XCTUnwrap(ManualWaterAddition(id: recordID(), workspaceID: workspace, occurredAt: instant(time),
                                         eventTimeZone: eventZone, volume: amount(value), method: .enteredAmount))
    }
}
