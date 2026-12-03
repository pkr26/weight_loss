import DomainTypes
import FastingDomain
import Foundation
import XCTest

final class FastingEndPreparationTests: XCTestCase {
    func testExplicitEarlyStopUsesTheObservedTimeAndNeedsNoReason() throws {
        let session = try activeSession()
        let end = try instant(2_001)
        let review = try clockReview(for: session, lastSample: instant(2_000))
        let request = try FastingEndPreparation(session: session, observedAt: end, clockReview: review)

        XCTAssertEqual(request.expectedSession, session)
        XCTAssertEqual(request.observedAt, end)
        XCTAssertEqual(request.proposal, .ready(FastEndPayload(endAt: end)))
        XCTAssertEqual(request.clockReviewAfterObservation, try review.observing(end))
        XCTAssertEqual(session.state, .active)
    }

    func testBackwardsAndAlreadyLatchedClockPreserveStopWithoutAnEndTime() throws {
        let session = try activeSession()
        let review = try clockReview(for: session, lastSample: instant(2_000))
        let backwards = try instant(1_999)
        let request = try FastingEndPreparation(session: session, observedAt: backwards, reason: .wellbeing,
                                                clockReview: review)
        XCTAssertEqual(request.proposal, .needsTimeReview(reason: .wellbeing))

        let latched = try XCTUnwrap(request.clockReviewAfterObservation)
        XCTAssertEqual(latched.session, session)
        XCTAssertEqual(latched.state, .reviewRequired(.backwardClockChange))
        let future = try instant(3_000)
        let retry = try FastingEndPreparation(session: session, observedAt: future, clockReview: latched)
        XCTAssertEqual(retry.proposal, .needsTimeReview(reason: nil))
        XCTAssertEqual(retry.clockReviewAfterObservation, latched)
    }

    func testMissingAndForeignClockEvidenceCannotSupplyAnEndTime() throws {
        let session = try activeSession()
        let other = try activeSession()
        let observed = try instant(3_000)
        let foreign = try clockReview(for: other, lastSample: instant(2_000))
        let laterTarget = try session.withTarget(7_200)
        let prior = try clockReview(for: session, lastSample: instant(2_000))

        XCTAssertEqual(try FastingEndPreparation(session: session, observedAt: observed, clockReview: nil).proposal,
                       .needsTimeReview(reason: nil))
        let foreignRequest = try FastingEndPreparation(session: session, observedAt: observed, clockReview: foreign)
        XCTAssertEqual(foreignRequest.proposal, .needsTimeReview(reason: nil))
        XCTAssertNil(foreignRequest.clockReviewAfterObservation)
        XCTAssertEqual(try FastingEndPreparation(session: laterTarget, observedAt: observed, clockReview: prior).proposal,
                       .needsTimeReview(reason: nil))
    }

    func testClockBindingAndCompletedSessionRejection() throws {
        let session = try activeSession()
        let review = try clockReview(for: session, lastSample: session.startedAt)
        XCTAssertEqual(try FastingEndPreparation(session: session, observedAt: session.startedAt,
                                                clockReview: review).proposal, .needsTimeReview(reason: nil))
        let end = try instant(3_000)
        let completed = try session.ending(at: end, observed: end)
        XCTAssertThrowsError(try FastingSessionClockReview(session: completed, observedAt: end)) {
            XCTAssertEqual($0 as? FastingSessionError, .alreadyCompleted)
        }
        XCTAssertThrowsError(try FastingEndPreparation(session: completed, observedAt: end, clockReview: review)) {
            XCTAssertEqual($0 as? FastingSessionError, .alreadyCompleted)
        }
    }

    private func activeSession() throws -> FastingSession {
        let start = try instant(1_000)
        return try FastingSession.start(id: XCTUnwrap(RecordID(rawValue: UUID())),
                                        workspaceID: XCTUnwrap(WorkspaceID(rawValue: UUID())),
                                        at: start, observed: start, targetSeconds: 3_600)
    }

    private func clockReview(for session: FastingSession, lastSample: Instant) throws -> FastingSessionClockReview {
        try FastingSessionClockReview(session: session, observedAt: lastSample)
    }

    private func instant(_ milliseconds: Int64) throws -> Instant {
        try XCTUnwrap(Instant(millisecondsSince1970: milliseconds))
    }
}
