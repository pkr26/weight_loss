import DomainTypes
import FastingDomain
import Foundation
import XCTest

final class FastingActionPolicyTests: XCTestCase {
    func testFutureFastingActionsRequireReviewEvenWithAnActiveSession() throws {
        let active = try makeSession()
        let history = try FastingSessionHistory(workspaceID: active.workspaceID, sessions: [active])
        let gated: [FastingAction] = [.start, .changeTarget, .recommend, .plan, .reminder, .restrictionFocusedChallenge]
        for action in gated {
            XCTAssertEqual(FastingActionPolicy.whileReviewIsPending(action, history: nil),
                           .unavailable(.qualifiedReviewRequired))
            XCTAssertEqual(FastingActionPolicy.whileReviewIsPending(action, history: history),
                           .unavailable(.qualifiedReviewRequired))
        }
    }

    func testEndUsesOnlyTheActiveRecordAndKeepsUnavailableDistinct() throws {
        let first = try makeSession()
        let boundary = try instant(2_000)
        let completed = try first.ending(at: boundary, observed: boundary)
        let second = try FastingSession.start(
            id: try XCTUnwrap(RecordID(rawValue: UUID())), workspaceID: first.workspaceID,
            at: boundary, observed: boundary
        )
        let history = try FastingSessionHistory(workspaceID: first.workspaceID, sessions: [completed, second])
        let completedOnly = try FastingSessionHistory(workspaceID: first.workspaceID, sessions: [completed])
        let empty = try FastingSessionHistory(workspaceID: first.workspaceID)

        XCTAssertEqual(FastingActionPolicy.whileReviewIsPending(.end, history: history), .endActiveSession(second.id))
        XCTAssertEqual(FastingActionPolicy.whileReviewIsPending(.end, history: completedOnly), .unavailable(.noActiveSession))
        XCTAssertEqual(FastingActionPolicy.whileReviewIsPending(.end, history: empty), .unavailable(.noActiveSession))
        XCTAssertEqual(FastingActionPolicy.whileReviewIsPending(.end, history: nil), .unavailable(.historyUnavailable))
    }

    func testManualNonFastingToolsRemainAvailableDuringStorageUnavailability() {
        XCTAssertEqual(FastingActionPolicy.whileReviewIsPending(.manualNonFasting, history: nil), .available)
    }

    private func makeSession() throws -> FastingSession {
        let started = try instant(1_000)
        return try FastingSession.start(
            id: try XCTUnwrap(RecordID(rawValue: UUID())), workspaceID: try XCTUnwrap(WorkspaceID(rawValue: UUID())),
            at: started, observed: started
        )
    }

    private func instant(_ milliseconds: Int64) throws -> Instant {
        try XCTUnwrap(Instant(millisecondsSince1970: milliseconds))
    }
}
