import DomainTypes
import FastingDomain
import Foundation
import ProgressDomain
import XCTest

final class CompletedFastCalendarTests: XCTestCase {
    func testCrossMidnightFastCountsOnceAndActiveFastStaysOutOfTotals() throws {
        let workspace = try workspaceID()
        let first = try completed(workspace, "2026-07-01T23:00:00.000Z", "2026-07-02T00:00:00.001Z")
        let second = try completed(workspace, "2026-07-02T01:00:00.000Z", "2026-07-02T01:01:00.000Z")
        let active = try session(workspace, "2026-07-03T00:00:00.000Z")
        let history = try FastingSessionHistory(workspaceID: workspace, sessions: [second, active, first])
        let calendar = try CompletedFastCalendar(history: history, reportingTimeZone: utc())

        XCTAssertEqual(calendar.workspaceID, workspace)
        XCTAssertNil(try calendar.day(day("2026-07-01")))
        XCTAssertNil(try calendar.day(day("2026-07-03")))
        let entry = try XCTUnwrap(calendar.day(day("2026-07-02")))
        XCTAssertEqual(entry.sessions, [first, second])
        XCTAssertEqual(entry.durationMilliseconds, 3_660_001)
    }

    func testReportingZoneMovesOnlyTheCalendarDay() throws {
        let workspace = try workspaceID()
        let finish = "2026-03-09T06:59:59.999Z"
        let record = try completed(workspace, "2026-03-08T20:00:00.000Z", finish)
        let history = try FastingSessionHistory(workspaceID: workspace, sessions: [record])
        let losAngeles = try XCTUnwrap(TimeZone(identifier: "America/Los_Angeles"))
        let local = try CompletedFastCalendar(history: history, reportingTimeZone: losAngeles)
        let universal = try CompletedFastCalendar(history: history, reportingTimeZone: utc())

        XCTAssertEqual(local.days.map(\.day.rawValue), ["2026-03-08"])
        XCTAssertEqual(universal.days.map(\.day.rawValue), ["2026-03-09"])
        XCTAssertEqual(local.days.first?.durationMilliseconds, universal.days.first?.durationMilliseconds)
        XCTAssertEqual(local.days.first?.sessions, [record])
        XCTAssertEqual(universal.days.first?.sessions, [record])
    }

    func testOutOfRangeReportingDayFailsAndEmptyHistoryHasNoZeroBucket() throws {
        let workspace = try workspaceID()
        let record = try completed(workspace, "0001-01-01T00:00:00.000Z", "0001-01-01T00:00:00.001Z")
        let history = try FastingSessionHistory(workspaceID: workspace, sessions: [record])
        let earlier = try XCTUnwrap(TimeZone(secondsFromGMT: -3_600))
        XCTAssertThrowsError(try CompletedFastCalendar(history: history, reportingTimeZone: earlier)) {
            XCTAssertEqual($0 as? CompletedFastCalendarError, .unrepresentableEndDay)
        }
        let empty = try CompletedFastCalendar(history: FastingSessionHistory(workspaceID: workspace),
                                             reportingTimeZone: earlier)
        XCTAssertTrue(empty.days.isEmpty)
    }

    private func completed(_ workspace: WorkspaceID, _ start: String, _ end: String) throws -> FastingSession {
        let finish = try instant(end)
        return try session(workspace, start).ending(at: finish, observed: finish)
    }

    private func session(_ workspace: WorkspaceID, _ text: String) throws -> FastingSession {
        let start = try instant(text)
        return try FastingSession.start(id: XCTUnwrap(RecordID(rawValue: UUID())), workspaceID: workspace,
                                        at: start, observed: start)
    }

    private func instant(_ text: String) throws -> Instant {
        try JSONDecoder().decode(Instant.self, from: Data("\"\(text)\"".utf8))
    }

    private func workspaceID() throws -> WorkspaceID { try XCTUnwrap(WorkspaceID(rawValue: UUID())) }
    private func day(_ text: String) throws -> DayKey { try XCTUnwrap(DayKey(rawValue: text)) }
    private func utc() throws -> TimeZone { try XCTUnwrap(TimeZone(secondsFromGMT: 0)) }
}
