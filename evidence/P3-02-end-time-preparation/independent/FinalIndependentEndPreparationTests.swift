import DomainTypes
import FastingDomain
import Foundation
import XCTest

final class IndependentEndPreparationTests: XCTestCase {
    func testTimeEvidenceCannotCrossRecordWorkspaceOrCorrectedStart() throws {
        let start = try instant(1_000)
        let last = try instant(2_000)
        let now = try instant(2_345)
        let record = try XCTUnwrap(RecordID(rawValue: UUID()))
        let workspace = try XCTUnwrap(WorkspaceID(rawValue: UUID()))
        let original = try FastingSession.start(id: record, workspaceID: workspace, at: start, observed: start)
        let otherRecord = try FastingSession.start(id: XCTUnwrap(RecordID(rawValue: UUID())), workspaceID: workspace,
                                                    at: start, observed: start)
        let otherWorkspace = try FastingSession.start(id: record, workspaceID: XCTUnwrap(WorkspaceID(rawValue: UUID())),
                                                       at: start, observed: start)
        let history = try FastingSessionHistory(workspaceID: workspace, sessions: [original])
        let revised = try history.applying(.init(expected: original, proposal: .activeStart(instant(1_100))), observed: now)
        let corrected = try XCTUnwrap(revised.session(id: record))
        let review = try bind(original, last: last)
        for wrong in [otherRecord, otherWorkspace, corrected] {
            let result = try FastingEndPreparation(session: wrong, observedAt: now, reason: .other, clockReview: review)
            XCTAssertEqual(result.expectedSession, wrong)
            XCTAssertEqual(result.observedAt, now)
            XCTAssertEqual(result.proposal, .needsTimeReview(reason: .other))
            XCTAssertNil(result.clockReviewAfterObservation)
            XCTAssertEqual(wrong.state, .active)
        }
        let missing = try FastingEndPreparation(session: corrected, observedAt: now, reason: .wellbeing, clockReview: nil)
        XCTAssertEqual(missing.proposal, .needsTimeReview(reason: .wellbeing))
        XCTAssertNil(missing.clockReviewAfterObservation)
        let replacementEvidence = try bind(corrected, last: last)
        XCTAssertEqual(try FastingEndPreparation(session: corrected, observedAt: now,
                                               clockReview: replacementEvidence).proposal, .ready(.init(endAt: now)))
    }

    func testBackwardAndBeforeStartClockEvidenceNeverBecomesAnEndPayload() throws {
        let start = try instant(1_000)
        let workspace = try XCTUnwrap(WorkspaceID(rawValue: UUID()))
        let record = try XCTUnwrap(RecordID(rawValue: UUID()))
        let session = try FastingSession.start(id: record, workspaceID: workspace, at: start, observed: start)
        let previous = try instant(2_450)
        let rollback = try instant(2_449)
        let review = try bind(session, last: previous)
        let withoutMoment = try FastingEndPreparation(session: session, observedAt: rollback, reason: .wellbeing,
                                                       clockReview: review)
        XCTAssertEqual(withoutMoment.proposal, .needsTimeReview(reason: .wellbeing))
        XCTAssertEqual(withoutMoment.observedAt, rollback)

        let afterRollback = try XCTUnwrap(withoutMoment.clockReviewAfterObservation)
        XCTAssertEqual(afterRollback.session, session)
        let beforeStart = try bind(session, last: instant(999))
        let farLater = try instant(50_000)
        XCTAssertEqual(afterRollback.state, .reviewRequired(.backwardClockChange))
        XCTAssertEqual(beforeStart.state, .reviewRequired(.observationBeforeStart))
        for evidence in [afterRollback, beforeStart] {
            let result = try FastingEndPreparation(session: session, observedAt: farLater, reason: nil,
                                                   clockReview: evidence)
            XCTAssertEqual(result.proposal, .needsTimeReview(reason: nil))
            XCTAssertEqual(result.clockReviewAfterObservation, evidence)
        }
        XCTAssertEqual(try FastingEndPreparation(session: session, observedAt: start, reason: .other,
                                                clockReview: bind(session, last: start)).proposal,
                       .needsTimeReview(reason: .other))
    }

    func testValidExactMillisecondsAndOptionalReasonUseCanonicalPayload() throws {
        let start = try instant(1_000)
        let end = try instant(2_345)
        let workspace = try XCTUnwrap(WorkspaceID(rawValue: UUID()))
        let record = try XCTUnwrap(RecordID(rawValue: UUID()))
        let session = try FastingSession.start(id: record, workspaceID: workspace, at: start, observed: start)
        let evidence = try bind(session, last: end)
        for reason: FastEndReason? in [nil, .choseToEat] {
            let request = try FastingEndPreparation(session: session, observedAt: end, reason: reason, clockReview: evidence)
            guard case .ready(let payload) = request.proposal else { return XCTFail("expected a ready payload") }
            XCTAssertEqual(payload.endAt, end)
            XCTAssertEqual(payload.endReason, reason)
            let object = try XCTUnwrap(JSONSerialization.jsonObject(with: JSONEncoder().encode(payload)) as? [String: String])
            XCTAssertEqual(object["end_at"], "1970-01-01T00:00:02.345Z")
            XCTAssertEqual(object["end_reason"], reason?.rawValue)
            XCTAssertEqual(object.count, reason == nil ? 1 : 2)
            XCTAssertEqual(request.expectedSession.state, .active)
        }
    }

    private func bind(_ session: FastingSession, last: Instant) throws -> FastingSessionClockReview {
        try FastingSessionClockReview(session: session, observedAt: last)
    }

    private func instant(_ value: Int64) throws -> Instant {
        try XCTUnwrap(Instant(millisecondsSince1970: value))
    }
}
