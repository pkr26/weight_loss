import DomainTypes
import Foundation
import HabitsDomain
import XCTest

final class ManualWaterHistoryTests: XCTestCase {
    func testExactFractionalTotalsAndNoRecordedDay() throws {
        let workspace = try workspaceID()
        let utc = try XCTUnwrap(TimeZone(secondsFromGMT: 0))
        let additions = try ["0.100001", "0.200002"].map {
            try addition(workspace, at: "2026-07-02T01:00:00.000Z", zone: utc, volume: $0)
        }
        let history = try ManualWaterHistory(workspaceID: workspace, additions: additions)

        XCTAssertEqual(try history.recordedVolume(on: day("2026-07-02"), reportingTimeZone: utc),
                       Quantity(decimalString: "0.300003"))
        XCTAssertNil(try history.recordedVolume(on: day("2026-07-03"), reportingTimeZone: utc))
    }

    func testReportingZoneRegroupsDayAcrossTheDaylightSavingBoundary() throws {
        let workspace = try workspaceID()
        let losAngeles = try XCTUnwrap(TimeZone(identifier: "America/Los_Angeles"))
        let captured = try XCTUnwrap(TimeZone(identifier: "America/Phoenix"))
        let utc = try XCTUnwrap(TimeZone(secondsFromGMT: 0))
        let latest = try addition(workspace, at: "2026-03-09T07:00:00.000Z", zone: captured, volume: "2")
        let before = try addition(workspace, at: "2026-03-09T06:59:59.999Z", zone: captured, volume: "3")
        let history = try ManualWaterHistory(workspaceID: workspace, additions: [latest, before])
        XCTAssertEqual(try history.recordedVolume(on: day("2026-03-08"), reportingTimeZone: losAngeles),
                       Quantity(decimalString: "3"))
        XCTAssertEqual(try history.recordedVolume(on: day("2026-03-09"), reportingTimeZone: losAngeles),
                       Quantity(decimalString: "2"))
        XCTAssertEqual(try history.recordedVolume(on: day("2026-03-09"), reportingTimeZone: utc),
                       Quantity(decimalString: "5"))
        XCTAssertEqual(history.additions, [latest, before])
        XCTAssertEqual(history.additions.map(\.eventTimeZoneID), [captured.identifier, captured.identifier])
    }

    func testWorkspaceDuplicateAndNonpositiveAdditionsAreRejected() throws {
        let workspace = try workspaceID()
        let utc = try XCTUnwrap(TimeZone(secondsFromGMT: 0))
        let sample = try addition(workspace, at: "2026-07-02T01:00:00.000Z", zone: utc, volume: "1")
        XCTAssertThrowsError(try ManualWaterHistory(workspaceID: workspaceID(), additions: [sample])) {
            XCTAssertEqual($0 as? ManualWaterHistoryError, .foreignWorkspace)
        }
        XCTAssertThrowsError(try ManualWaterHistory(workspaceID: workspace, additions: [sample, sample])) {
            XCTAssertEqual($0 as? ManualWaterHistoryError, .duplicateRecord)
        }
        for value in ["0", "-0.1"] {
            XCTAssertNil(ManualWaterAddition(id: sample.id, workspaceID: workspace, occurredAt: sample.occurredAt,
                                             eventTimeZone: utc, volume: try XCTUnwrap(Quantity(decimalString: value)),
                                             method: .enteredAmount))
        }
    }

    func testTotalOverflowAndUnsupportedReportingDayAreExplicit() throws {
        let workspace = try workspaceID()
        let utc = try XCTUnwrap(TimeZone(secondsFromGMT: 0))
        let values = try ["99999999999999.999999", "0.000001"].map {
            try addition(workspace, at: "2026-07-02T01:00:00.000Z", zone: utc, volume: $0)
        }
        let overflow = try ManualWaterHistory(workspaceID: workspace, additions: values)
        XCTAssertThrowsError(try overflow.recordedVolume(on: day("2026-07-02"), reportingTimeZone: utc)) {
            XCTAssertEqual($0 as? ManualWaterHistoryError, .totalOutOfRange)
        }

        let first = try addition(workspace, at: "0001-01-01T00:00:00.000Z", zone: utc, volume: "1")
        let earlier = try XCTUnwrap(TimeZone(secondsFromGMT: -3_600))
        let unrepresentable = try ManualWaterHistory(workspaceID: workspace, additions: [first])
        XCTAssertThrowsError(try unrepresentable.recordedVolume(on: day("0001-01-01"), reportingTimeZone: earlier)) {
            XCTAssertEqual($0 as? ManualWaterHistoryError, .unrepresentableReportingDay)
        }
    }

    private func workspaceID() throws -> WorkspaceID { try XCTUnwrap(WorkspaceID(rawValue: UUID())) }

    private func day(_ text: String) throws -> DayKey { try XCTUnwrap(DayKey(rawValue: text)) }

    private func addition(_ workspace: WorkspaceID, at text: String, zone: TimeZone, volume: String) throws -> ManualWaterAddition {
        let occurredAt = try JSONDecoder().decode(Instant.self, from: Data("\"\(text)\"".utf8))
        return try XCTUnwrap(ManualWaterAddition(id: XCTUnwrap(RecordID(rawValue: UUID())), workspaceID: workspace,
                                                 occurredAt: occurredAt, eventTimeZone: zone,
                                                 volume: XCTUnwrap(Quantity(decimalString: volume)), method: .enteredAmount))
    }
}
