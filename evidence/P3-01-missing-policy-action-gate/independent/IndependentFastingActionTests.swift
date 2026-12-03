import DomainTypes
import FastingDomain
import Foundation
import XCTest

final class IndependentFastingActionTests: XCTestCase {
    func testEndSelectsTheExactActiveIDInAnUnsortedHistory() throws {
        let workspace = try fixtureWorkspace()
        let completed = try closedSessions(in: workspace)
        let current = try activeSession(in: workspace)
        let order = [completed[3], completed[1], completed[2], completed[0], current]
        let history = try FastingSessionHistory(workspaceID: workspace, sessions: order)
        XCTAssertEqual(history.sessions, order)
        XCTAssertEqual(FastingActionPolicy.whileReviewIsPending(.end, history: history), .endActiveSession(current.id))
        let reverse = try FastingSessionHistory(workspaceID: workspace, sessions: Array(order.reversed()))
        XCTAssertEqual(FastingActionPolicy.whileReviewIsPending(.end, history: reverse), .endActiveSession(current.id))
        XCTAssertEqual(history.sessions, order)
    }

    func testEndDistinguishesMissingReadBothFromKnownEmptyAndFromCompletedOnly() throws {
        let workspace = try fixtureWorkspace()
        let empty = try FastingSessionHistory(workspaceID: workspace)
        let closed = try FastingSessionHistory(workspaceID: workspace, sessions: closedSessions(in: workspace))
        let unavailable = FastingActionPolicy.whileReviewIsPending(.end, history: nil)
        XCTAssertEqual(unavailable, .unavailable(.historyUnavailable))
        for known in [empty, closed] {
            let outcome = FastingActionPolicy.whileReviewIsPending(.end, history: known)
            XCTAssertEqual(outcome, .unavailable(.noActiveSession))
            XCTAssertNotEqual(outcome, unavailable)
        }
    }

    func testManualAvailableAndFutureActionsDeniedAcrossAllHistoryStates() throws {
        let workspace = try fixtureWorkspace()
        let closed = try closedSessions(in: workspace)
        let current = try activeSession(in: workspace)
        let noReview: [FastingAction] = [.start, .changeTarget, .recommend, .plan, .reminder, .restrictionFocusedChallenge]
        let snapshots: [FastingSessionHistory?] = [nil]
            + (try [[], closed, [current], closed + [current]].map {
                try FastingSessionHistory(workspaceID: workspace, sessions: $0)
            })
        for history in snapshots {
            XCTAssertEqual(FastingActionPolicy.whileReviewIsPending(.manualNonFasting, history: history), .available)
            for action in noReview {
                XCTAssertEqual(FastingActionPolicy.whileReviewIsPending(action, history: history),
                               .unavailable(.qualifiedReviewRequired))
            }
        }
    }

    private func fixtureWorkspace() throws -> WorkspaceID {
        try XCTUnwrap(WorkspaceID(rawValue: UUID()))
    }

    private func closedSessions(in workspace: WorkspaceID) throws -> [FastingSession] {
        try [0, 10, 20, 30].map { begin in
            let start = try instant(Int64(begin))
            let end = try instant(Int64(begin + 10))
            let active = try FastingSession.start(id: try XCTUnwrap(RecordID(rawValue: UUID())),
                                                  workspaceID: workspace, at: start, observed: start)
            return try active.ending(at: end, observed: end)
        }
    }

    private func activeSession(in workspace: WorkspaceID) throws -> FastingSession {
        let time = try instant(40)
        return try FastingSession.start(id: try XCTUnwrap(RecordID(rawValue: UUID())),
                                        workspaceID: workspace, at: time, observed: time)
    }

    private func instant(_ value: Int64) throws -> Instant {
        try XCTUnwrap(Instant(millisecondsSince1970: value))
    }
}
