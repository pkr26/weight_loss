import DomainTypes
import FastingDomain
import Foundation
import ProgressDomain
import XCTest

final class IndependentFastCalendarTests: XCTestCase {
    func testFallBackMidnightAndRepeatedWallHourUseRecordedEndInstants() throws {
        let workspace = try makeWorkspace()
        let dateBefore = try completed(workspace, from: "2024-11-03T06:59:59.997Z", to: "2024-11-03T06:59:59.999Z")
        let exactMidnight = try completed(workspace, from: "2024-11-03T06:59:59.999Z", to: "2024-11-03T07:00:00.000Z")
        let repeatedHour = try completed(workspace, from: "2024-11-03T08:59:00.000Z", to: "2024-11-03T09:01:00.000Z")
        let pacific = try zone("America/Los_Angeles")
        let input = try FastingSessionHistory(workspaceID: workspace, sessions: [repeatedHour, dateBefore, exactMidnight])
        let result = try CompletedFastCalendar(history: input, reportingTimeZone: pacific)

        XCTAssertEqual(result.workspaceID, workspace)
        XCTAssertEqual(result.days.map(\.day.rawValue), ["2024-11-02", "2024-11-03"])
        let earlier = try XCTUnwrap(result.day(key("2024-11-02")))
        let later = try XCTUnwrap(result.day(key("2024-11-03")))
        XCTAssertEqual(earlier.sessions.map(\.id), [dateBefore.id])
        XCTAssertEqual(earlier.durationMilliseconds, 2)
        XCTAssertEqual(later.sessions.map(\.id), [exactMidnight.id, repeatedHour.id])
        XCTAssertEqual(later.durationMilliseconds, 120_001)
        let reversed = try FastingSessionHistory(workspaceID: workspace, sessions: Array(input.sessions.reversed()))
        XCTAssertEqual(try CompletedFastCalendar(history: reversed, reportingTimeZone: pacific), result)
        XCTAssertEqual(input.sessions, [repeatedHour, dateBefore, exactMidnight])
    }

    func testAdjacentCompletedFastDurationsRemainExactAcrossTheEntireRepresentedRange() throws {
        let workspace = try makeWorkspace()
        let first = try completed(workspace, from: "0001-01-01T00:00:00.000Z", to: "9999-12-31T00:00:00.000Z")
        let last = try completed(workspace, from: "9999-12-31T00:00:00.000Z", to: "9999-12-31T23:59:59.999Z")
        let utc = try zone("Etc/UTC")
        let history = try FastingSessionHistory(workspaceID: workspace, sessions: [last, first])
        let projection = try CompletedFastCalendar(history: history, reportingTimeZone: utc)
        let supportedTotal = Instant.maximumMillisecondsSince1970 - Instant.minimumMillisecondsSince1970
        XCTAssertEqual(projection.days.map(\.day.rawValue), ["9999-12-31"])
        let day = try XCTUnwrap(projection.day(key("9999-12-31")))
        XCTAssertEqual(day.sessions, [first, last])
        XCTAssertEqual(day.durationMilliseconds, supportedTotal)
        XCTAssertNil(try projection.day(key("0001-01-01")))
    }

    func testActiveOnlyHistoryIsAbsentEvenWhenItsStartWouldBeOutOfRangeInTheReportingZone() throws {
        let workspace = try makeWorkspace()
        let east = try zone("Pacific/Kiritimati")
        let utc = try zone("Etc/UTC")
        for wire in ["2024-01-01T12:00:00.000Z", "9999-12-31T23:59:59.999Z"] {
            let boundary = try instant(wire)
            let active = try FastingSession.start(id: XCTUnwrap(RecordID(rawValue: UUID())), workspaceID: workspace,
                                                  at: boundary, observed: boundary)
            let history = try FastingSessionHistory(workspaceID: workspace, sessions: [active])
            for reporting in [east, utc] {
                let projection = try CompletedFastCalendar(history: history, reportingTimeZone: reporting)
                XCTAssertEqual(projection.workspaceID, workspace)
                XCTAssertTrue(projection.days.isEmpty)
                XCTAssertNil(try projection.day(key("9999-12-31")))
            }
        }
    }

    private func makeWorkspace() throws -> WorkspaceID { try XCTUnwrap(WorkspaceID(rawValue: UUID())) }
    private func zone(_ value: String) throws -> TimeZone { try XCTUnwrap(TimeZone(identifier: value)) }
    private func key(_ value: String) throws -> DayKey { try XCTUnwrap(DayKey(rawValue: value)) }

    private func completed(_ workspace: WorkspaceID, from start: String, to finish: String) throws -> FastingSession {
        let began = try instant(start)
        let ended = try instant(finish)
        return try FastingSession.start(id: XCTUnwrap(RecordID(rawValue: UUID())), workspaceID: workspace,
                                        at: began, observed: began).ending(at: ended, observed: ended)
    }

    private func instant(_ text: String) throws -> Instant {
        try JSONDecoder().decode(Instant.self, from: JSONEncoder().encode(text))
    }
}
