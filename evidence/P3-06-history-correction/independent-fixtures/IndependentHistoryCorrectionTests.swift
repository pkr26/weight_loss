import DomainTypes
import FastingDomain
import Foundation
import XCTest

final class IndependentHistoryCorrectionTests: XCTestCase {
    private func uuid(_ n: Int) -> UUID { UUID(uuidString: String(format: "00000000-0000-4000-8000-%012llx", UInt64(n)))! }
    private func workspace(_ n: Int = 1) -> WorkspaceID { WorkspaceID(rawValue: uuid(n))! }
    private func record(_ n: Int) -> RecordID { RecordID(rawValue: uuid(n))! }
    private func instant(_ n: Int64) -> Instant { Instant(millisecondsSince1970: n)! }
    private func active(_ id: Int, _ start: Int64, workspace w: Int = 1, target: Int64? = nil) throws -> FastingSession {
        try FastingSession.start(id: record(id), workspaceID: workspace(w), at: instant(start), observed: instant(start), targetSeconds: target)
    }
    private func completed(_ id: Int, _ start: Int64, _ end: Int64, workspace w: Int = 1, target: Int64? = nil, reason: FastEndReason? = nil) throws -> FastingSession {
        try active(id, start, workspace: w, target: target).ending(at: instant(end), observed: instant(end), reason: reason)
    }
    private func history(_ values: [FastingSession]) throws -> FastingSessionHistory { try .init(workspaceID: workspace(), sessions: values) }
    private func proposal(_ expected: FastingSession, _ value: FastingHistoryCorrectionProposal) -> FastingHistoryCorrection { .init(expected: expected, proposal: value) }

    func testCompletedCorrectionPreservesReasonIdentityTargetOrderAndExactValues() throws {
        let a = try completed(10, 0, 10, target: 2, reason: .wellbeing)
        let b = try completed(11, 20, 30)
        let current = try history([b, a]); let unchanged = current
        let changed = try current.applying(proposal(a, .completedInterval(start: instant(-3), end: instant(12))), observed: instant(30))
        XCTAssertEqual(current, unchanged); XCTAssertEqual(changed.sessions.map(\.id), [b.id, a.id])
        let c = changed.sessions[1]
        XCTAssertEqual(c.id, a.id); XCTAssertEqual(c.workspaceID, a.workspaceID); XCTAssertEqual(c.targetSeconds, 2)
        XCTAssertEqual(c.startedAt, instant(-3)); XCTAssertEqual(c.state, .completed(end: instant(12), reason: .wellbeing))
        XCTAssertEqual(try c.completedDurationMilliseconds(), 15); XCTAssertEqual(changed.sessions[0], b)
        let noReason = try current.applying(proposal(b, .completedInterval(start: instant(12), end: instant(20))), observed: instant(30))
        XCTAssertEqual(noReason.sessions[0].state, .completed(end: instant(20), reason: nil))
    }

    func testActiveCorrectionKeepsTargetAndNeverEndsAtOrAfterGoal() throws {
        let first = try completed(20, 0, 10), live = try active(21, 15, target: 0)
        let original = try history([live, first])
        let result = try original.applying(proposal(live, .activeStart(instant(10))), observed: instant(30))
        XCTAssertEqual(result.sessions[0].id, live.id); XCTAssertEqual(result.sessions[0].targetSeconds, 0)
        XCTAssertEqual(result.sessions[0].state, .active); XCTAssertEqual(result.sessions[0].startedAt, instant(10))
        XCTAssertEqual(try result.sessions[0].timer(observed: instant(30)).targetProgress, .reached)
        XCTAssertEqual(result.sessions[1], first); XCTAssertEqual(original.sessions, [live, first])
    }

    func testStaleMissingForeignAndWrongKindRejectWithoutChangingHistory() throws {
        let a = try completed(30, 0, 10, reason: .goal), live = try active(31, 20, target: 7)
        let original = try history([a, live]), old = original
        let stale = try completed(30, 0, 9, reason: .goal)
        let missing = try completed(39, 0, 9)
        let foreign = try completed(30, 0, 10, workspace: 9, reason: .goal)
        let cases: [(FastingHistoryCorrection, FastingHistoryCorrectionError)] = [
            (proposal(stale, .completedInterval(start: instant(0), end: instant(9))), .staleSession),
            (proposal(missing, .completedInterval(start: instant(0), end: instant(9))), .missingSession),
            (proposal(foreign, .completedInterval(start: instant(0), end: instant(9))), .foreignWorkspace),
            (proposal(a, .activeStart(instant(1))), .wrongSessionState),
            (proposal(live, .completedInterval(start: instant(11), end: instant(12))), .wrongSessionState)
        ]
        for (correction, expected) in cases {
            XCTAssertThrowsError(try original.applying(correction, observed: instant(30))) { XCTAssertEqual($0 as? FastingHistoryCorrectionError, expected) }
            XCTAssertEqual(original, old)
        }
    }

    func testFutureEqualReversedAndOneMillisecondBoundary() throws {
        let value = try completed(40, 0, 10), original = try history([value]), copy = original
        for (s, e, now) in [(Int64(2), Int64(2), Int64(10)), (3, 2, 10), (1, 11, 10), (11, 12, 10)] {
            XCTAssertThrowsError(try original.applying(proposal(value, .completedInterval(start: instant(s), end: instant(e))), observed: instant(now)))
            XCTAssertEqual(original, copy)
        }
        let corrected = try original.applying(proposal(value, .completedInterval(start: instant(9), end: instant(10))), observed: instant(10))
        XCTAssertEqual(try corrected.sessions[0].completedDurationMilliseconds(), 1)
        let live = try active(41, 0), liveHistory = try history([live])
        XCTAssertThrowsError(try liveHistory.applying(proposal(live, .activeStart(instant(11))), observed: instant(10)))
        XCTAssertEqual(liveHistory.sessions, [live])
    }

    func testRepairOfPreviouslyFutureTimestampsDoesNotRequireAcceptingFutureValues() throws {
        let old = try completed(50, 10, 20, reason: .other), original = try history([old])
        let corrected = try original.applying(proposal(old, .completedInterval(start: instant(1), end: instant(8))), observed: instant(9))
        XCTAssertEqual(corrected.sessions[0].startedAt, instant(1)); XCTAssertEqual(corrected.sessions[0].state, .completed(end: instant(8), reason: .other))
        let live = try active(51, 10), liveHistory = try history([live])
        let activeFixed = try liveHistory.applying(proposal(live, .activeStart(instant(8))), observed: instant(9))
        XCTAssertEqual(activeFixed.sessions[0].state, .active); XCTAssertEqual(activeFixed.sessions[0].startedAt, instant(8))
    }

    func testAdjacentIsAllowedButOverlappingCompletedOrActiveIsRejected() throws {
        let a = try completed(60, 0, 10), b = try completed(61, 20, 30), live = try active(62, 40)
        let original = try history([live, b, a]); let before = original
        let adjacent = try original.applying(proposal(b, .completedInterval(start: instant(10), end: instant(40))), observed: instant(50))
        XCTAssertEqual(adjacent.sessions[1].startedAt, instant(10)); XCTAssertEqual(adjacent.sessions[1].state, .completed(end: instant(40), reason: nil))
        for (s, e) in [(Int64(9), Int64(20)), (10, 41), (11, 39)] {
            if s == 11 && e == 39 { continue }
            XCTAssertThrowsError(try original.applying(proposal(b, .completedInterval(start: instant(s), end: instant(e))), observed: instant(50))) {
                XCTAssertEqual($0 as? FastingSessionHistoryError, .overlappingIntervals)
            }
            XCTAssertEqual(original, before)
        }
        XCTAssertThrowsError(try original.applying(proposal(live, .activeStart(instant(29))), observed: instant(50))) {
            XCTAssertEqual($0 as? FastingSessionHistoryError, .overlappingIntervals)
        }
        XCTAssertEqual(original, before)
    }

    func testTargetEndMustRemainRepresentableWithoutClipping() throws {
        let max = Instant.maximumMillisecondsSince1970
        let live = try active(70, max - 2_000, target: 1), original = try history([live])
        let exact = try original.applying(proposal(live, .activeStart(instant(max - 1_000))), observed: instant(max))
        XCTAssertEqual(exact.sessions[0].startedAt, instant(max - 1_000)); XCTAssertEqual(exact.sessions[0].targetSeconds, 1)
        XCTAssertThrowsError(try original.applying(proposal(live, .activeStart(instant(max - 999))), observed: instant(max))) {
            XCTAssertEqual($0 as? FastingHistoryCorrectionError, .targetEndOutOfRange)
        }
        let large = try active(71, 0, target: Int64.max / 1_000), largeHistory = try history([large])
        XCTAssertThrowsError(try largeHistory.applying(proposal(large, .activeStart(instant(max))), observed: instant(max))) {
            XCTAssertEqual($0 as? FastingHistoryCorrectionError, .targetEndOutOfRange)
        }
        let finished = try completed(72, max - 2_000, max - 1_000, target: 1, reason: .correction)
        let finishedHistory = try history([finished])
        let exactFinished = try finishedHistory.applying(proposal(finished, .completedInterval(start: instant(max - 1_000), end: instant(max))), observed: instant(max))
        XCTAssertEqual(exactFinished.sessions[0].state, .completed(end: instant(max), reason: .correction))
        XCTAssertThrowsError(try finishedHistory.applying(proposal(finished, .completedInterval(start: instant(max - 999), end: instant(max))), observed: instant(max))) {
            XCTAssertEqual($0 as? FastingHistoryCorrectionError, .targetEndOutOfRange)
        }
        XCTAssertEqual(finishedHistory.sessions, [finished])
        XCTAssertEqual(original.sessions, [live]); XCTAssertEqual(largeHistory.sessions, [large])
    }

    func testAbsoluteInstantExtremesAndDstOffsetsRemainExact() throws {
        let min = Instant.minimumMillisecondsSince1970, max = Instant.maximumMillisecondsSince1970
        let old = try completed(80, 0, 1), original = try history([old])
        let full = try original.applying(proposal(old, .completedInterval(start: instant(min), end: instant(max))), observed: instant(max))
        XCTAssertEqual(try full.sessions[0].completedDurationMilliseconds(), max - min)
        let before = instant(1_710_054_000_000), after = instant(1_710_061_200_000)
        let dst = try original.applying(proposal(old, .completedInterval(start: before, end: after)), observed: after)
        XCTAssertEqual(dst.sessions[0].startedAt, before); XCTAssertEqual(dst.sessions[0].state, .completed(end: after, reason: nil))
        XCTAssertEqual(try dst.sessions[0].completedDurationMilliseconds(), 7_200_000)
    }

    func testCompletedCorrectionAgainstIndependentDiscreteTickOracle() throws {
        let a = try completed(90, -6, -3), edited = try completed(91, 0, 3), c = try completed(92, 6, 9), live = try active(93, 12)
        let orders = [[a, edited, c, live], [live, c, edited, a], [edited, live, a, c], [c, a, live, edited]]
        let occupied = Set(Array(-6 ..< -3) + Array(6 ..< 9) + Array(12 ..< 17))
        var tested = 0
        for values in orders {
            let original = try history(values)
            for s in -9...14 {
                for e in (s + 1)...16 {
                    let overlaps = !Set(s..<e).isDisjoint(with: occupied)
                    do {
                        let result = try original.applying(proposal(edited, .completedInterval(start: instant(Int64(s)), end: instant(Int64(e)))), observed: instant(16))
                        XCTAssertFalse(overlaps, "accepted overlap [\(s),\(e))")
                        XCTAssertEqual(result.sessions.map(\.id), values.map(\.id))
                        let changed = try XCTUnwrap(result.sessions.first { $0.id == edited.id })
                        XCTAssertEqual(changed.startedAt, instant(Int64(s))); XCTAssertEqual(changed.state, .completed(end: instant(Int64(e)), reason: nil))
                    } catch {
                        XCTAssertTrue(overlaps, "rejected valid [\(s),\(e)): \(error)")
                        XCTAssertEqual(error as? FastingSessionHistoryError, .overlappingIntervals)
                    }
                    XCTAssertEqual(original.sessions, values); tested += 1
                }
            }
        }
        XCTAssertGreaterThan(tested, 1_000)
        print("INDEPENDENT_HISTORY_CORRECTION_ORACLE_CASES=\(tested)")
    }
    func testPureCorrectionDoesNotEnforceOrClearIndependentClockReviewLatch() throws {
        let old = try active(100, 10)
        let initial = try FastingClockReviewLatch(startedAt: instant(10), observed: instant(20))
        let latched = try initial.observing(instant(19))
        XCTAssertEqual(latched.state, .reviewRequired(.backwardClockChange))
        let original = try history([old])
        // This value operation does not receive or enforce the latch. A future
        // integration must not treat success as authorization to persist it.
        let corrected = try original.applying(proposal(old, .activeStart(instant(8))), observed: instant(19))
        XCTAssertEqual(corrected.sessions[0].startedAt, instant(8))
        XCTAssertEqual(latched.state, .reviewRequired(.backwardClockChange))
        XCTAssertNil(latched.currentProjection)
        XCTAssertThrowsError(try latched.observing(instant(21))) {
            XCTAssertEqual($0 as? FastingClockReviewError, .reviewRequired)
        }
        XCTAssertEqual(original.sessions, [old])
    }

}
