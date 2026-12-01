import DomainTypes
import FastingDomain
import Foundation
import XCTest

final class IndependentClockReviewLatchTests: XCTestCase {
    private func instant(_ value: Int64) -> Instant { Instant(millisecondsSince1970: value)! }
    private func latch(start: Int64 = 1_000, observed: Int64 = 1_000, target: Int64? = nil) throws -> FastingClockReviewLatch {
        try FastingClockReviewLatch(startedAt: instant(start), observed: instant(observed), targetSeconds: target)
    }

    func testInitialBeforeStartLatchesWithoutInventingAcceptedObservation() throws {
        let review = try latch(start: 1_000, observed: 999, target: 3)
        XCTAssertEqual(review.state, .reviewRequired(.observationBeforeStart))
        XCTAssertNil(review.lastAccepted); XCTAssertNil(review.currentProjection)
        XCTAssertEqual(review.startedAt, instant(1_000)); XCTAssertEqual(review.targetSeconds, 3)
        let saved = review
        for value in [Int64(999), 1_000, 2_000] {
            XCTAssertThrowsError(try review.observing(instant(value))) { XCTAssertEqual($0 as? FastingClockReviewError, .reviewRequired) }
        }
        for target: Int64? in [nil, 0, 3, -1, Int64.max] {
            XCTAssertThrowsError(try review.withTarget(target)) { XCTAssertEqual($0 as? FastingClockReviewError, .reviewRequired) }
        }
        XCTAssertEqual(review, saved); XCTAssertNil(review.lastAccepted); XCTAssertNil(review.currentProjection)
    }

    func testBackwardAfterStartLatchesAndCatchUpCannotClearIt() throws {
        let prior = try latch(observed: 2_000, target: 10)
        let before = try XCTUnwrap(prior.lastAccepted)
        let review = try prior.observing(instant(1_999))
        XCTAssertEqual(review.state, .reviewRequired(.backwardClockChange))
        XCTAssertEqual(review.lastAccepted, before); XCTAssertNil(review.currentProjection)
        XCTAssertEqual(prior.state, .monitoring); XCTAssertEqual(prior.lastAccepted, before)
        let snapshot = review
        for candidate in [Int64(1_998), 2_000, 2_001, 9_999_999] {
            XCTAssertThrowsError(try review.observing(instant(candidate))) { XCTAssertEqual($0 as? FastingClockReviewError, .reviewRequired) }
        }
        for target: Int64? in [nil, 0, 1, -1, Int64.max] {
            XCTAssertThrowsError(try review.withTarget(target)) { XCTAssertEqual($0 as? FastingClockReviewError, .reviewRequired) }
        }
        XCTAssertEqual(review, snapshot); XCTAssertEqual(review.lastAccepted, before); XCTAssertNil(review.currentProjection)
    }

    func testBeforeStartAfterAcceptedSamplePreservesPreviousAndReason() throws {
        let monitoring = try latch(observed: 1_500, target: 1)
        let review = try monitoring.observing(instant(999))
        XCTAssertEqual(review.state, .reviewRequired(.observationBeforeStart))
        XCTAssertEqual(review.lastAccepted, monitoring.lastAccepted); XCTAssertNil(review.currentProjection)
        XCTAssertThrowsError(try review.observing(instant(1_500))) { XCTAssertEqual($0 as? FastingClockReviewError, .reviewRequired) }
        XCTAssertEqual(review.state, .reviewRequired(.observationBeforeStart))
    }

    func testEqualIncreasingSamplesAndReachedTargetDoNotEndSession() throws {
        let id = RecordID(rawValue: UUID(uuidString: "00000000-0000-4000-8000-000000000001")!)!
        let workspace = WorkspaceID(rawValue: UUID(uuidString: "00000000-0000-4000-8000-000000000002")!)!
        let session = try FastingSession.start(id: id, workspaceID: workspace, at: instant(1_000), observed: instant(1_000), targetSeconds: 1)
        let first = try latch(target: 1)
        XCTAssertEqual(try first.observing(instant(1_000)), first)
        let almost = try first.observing(instant(1_999))
        XCTAssertEqual(almost.currentProjection?.targetProgress, .remaining(milliseconds: 1))
        let reached = try almost.observing(instant(2_000))
        let after = try reached.observing(instant(2_001))
        XCTAssertEqual(reached.currentProjection?.targetProgress, .reached)
        XCTAssertEqual(after.currentProjection?.elapsedMilliseconds, 1_001)
        XCTAssertEqual(after.currentProjection?.targetProgress, .reached)
        XCTAssertEqual(after.state, .monitoring); XCTAssertEqual(session.state, .active)
        XCTAssertNil(try session.completedDurationMilliseconds())
    }

    func testInvalidTargetsAreInputErrorsNotClockWarnings() throws {
        for value in [Int64(-1), Int64.min] {
            XCTAssertThrowsError(try latch(target: value)) { XCTAssertEqual($0 as? FastingClockReviewError, .invalidTarget) }
            XCTAssertThrowsError(try latch(start: 1_000, observed: 999, target: value)) { XCTAssertEqual($0 as? FastingClockReviewError, .invalidTarget) }
        }
        let initial = try latch(observed: 1_001, target: 10), snapshot = initial
        XCTAssertThrowsError(try initial.withTarget(-1)) { XCTAssertEqual($0 as? FastingClockReviewError, .invalidTarget) }
        XCTAssertThrowsError(try initial.withTarget(Int64.max)) { XCTAssertEqual($0 as? FastingClockReviewError, .arithmeticOverflow) }
        XCTAssertThrowsError(try latch(start: 1_000, observed: 999, target: Int64.max)) { XCTAssertEqual($0 as? FastingClockReviewError, .arithmeticOverflow) }
        XCTAssertEqual(initial, snapshot); XCTAssertEqual(initial.state, .monitoring)
        let max = Int64.max / 1_000
        let largest = try initial.withTarget(max)
        XCTAssertEqual(largest.currentProjection?.targetProgress, .remaining(milliseconds: max * 1_000 - 1))
        XCTAssertEqual(initial.targetSeconds, 10)
        let zero = try initial.withTarget(0); XCTAssertEqual(zero.currentProjection?.targetProgress, .reached)
        XCTAssertEqual(zero.state, .monitoring)
    }

    func testValidTargetChangePreservesAcceptedTimeWithoutChangingOriginal() throws {
        let initial = try latch(observed: 1_500, target: 10)
        let changed = try initial.withTarget(1)
        XCTAssertEqual(changed.state, .monitoring)
        XCTAssertEqual(changed.lastAccepted?.lastObserved, instant(1_500))
        XCTAssertEqual(changed.currentProjection?.elapsedMilliseconds, 500)
        XCTAssertEqual(changed.currentProjection?.targetProgress, .remaining(milliseconds: 500))
        XCTAssertEqual(initial.targetSeconds, 10)
        XCTAssertEqual(initial.currentProjection?.targetProgress, .remaining(milliseconds: 9_500))
        let removed = try changed.withTarget(nil)
        XCTAssertNil(removed.targetSeconds); XCTAssertNil(removed.currentProjection?.targetProgress)
        XCTAssertEqual(removed.lastAccepted?.lastObserved, instant(1_500))
    }

    func testInstantBoundsAndExplicitReconstructionLimitation() throws {
        let min = Instant.minimumMillisecondsSince1970, max = Instant.maximumMillisecondsSince1970
        let initial = try latch(start: min, observed: min)
        let latest = try initial.observing(instant(max))
        XCTAssertEqual(latest.currentProjection?.elapsedMilliseconds, 315_537_897_599_999)
        let review = try latest.observing(instant(max - 1))
        XCTAssertEqual(review.state, .reviewRequired(.backwardClockChange))
        XCTAssertEqual(review.lastAccepted, latest.lastAccepted); XCTAssertNil(review.currentProjection)
        XCTAssertThrowsError(try review.observing(instant(max))) { XCTAssertEqual($0 as? FastingClockReviewError, .reviewRequired) }
        // Deliberate reconstruction discards review state. It is a value, not a
        // durable or authorization boundary; integration must prevent bypass.
        let reconstructed = try latch(start: min, observed: max)
        XCTAssertEqual(reconstructed.state, .monitoring); XCTAssertNotEqual(reconstructed, review)
    }

    func testForwardJumpAndUnsampledRollbackAreNotObservable() throws {
        let initial = try latch(start: 1_000, observed: 1_100)
        let forward = try initial.observing(instant(86_401_100))
        XCTAssertEqual(forward.state, .monitoring)
        XCTAssertEqual(forward.currentProjection?.elapsedMilliseconds, 86_400_100)
        // Both histories give the component the same samples, so a hidden
        // rollback between them cannot be inferred from this API alone.
        let sampledAfterHypotheticalHiddenRollback = try initial.observing(instant(1_200))
        let sampledWithoutHiddenRollback = try initial.observing(instant(1_200))
        XCTAssertEqual(sampledAfterHypotheticalHiddenRollback, sampledWithoutHiddenRollback)
    }

    func testReviewReasonAndErrorDoNotIncludeSampleValues() throws {
        let sample: Int64 = 1_723_456_789_876
        let value = try latch(start: 1_000, observed: sample)
        let review = try value.observing(instant(sample - 1))
        XCTAssertFalse(String(reflecting: review.state).contains(String(sample)))
        XCTAssertThrowsError(try review.observing(instant(sample))) { error in
            XCTAssertEqual(error as? FastingClockReviewError, .reviewRequired)
            XCTAssertFalse(String(reflecting: error).contains(String(sample)))
        }
    }

    func testOracleForEveryPriorAndSamplePairPreservesStickyState() throws {
        var count = 0
        for previous in stride(from: Int64(0), through: Int64(64), by: 2) {
            for sample in Int64(-2)...Int64(64) {
                let before = try latch(start: 10_000, observed: 10_000 + previous, target: 1)
                let result = try before.observing(instant(10_000 + sample))
                if sample < 0 {
                    XCTAssertEqual(result.state, .reviewRequired(.observationBeforeStart))
                    XCTAssertEqual(result.lastAccepted, before.lastAccepted); XCTAssertNil(result.currentProjection)
                    XCTAssertThrowsError(try result.observing(instant(10_000 + previous + 1))) { XCTAssertEqual($0 as? FastingClockReviewError, .reviewRequired) }
                } else if sample < previous {
                    XCTAssertEqual(result.state, .reviewRequired(.backwardClockChange))
                    XCTAssertEqual(result.lastAccepted, before.lastAccepted); XCTAssertNil(result.currentProjection)
                    XCTAssertThrowsError(try result.observing(instant(10_000 + previous + 1))) { XCTAssertEqual($0 as? FastingClockReviewError, .reviewRequired) }
                } else {
                    XCTAssertEqual(result.state, .monitoring)
                    XCTAssertEqual(result.lastAccepted?.lastObserved, instant(10_000 + sample))
                    XCTAssertEqual(result.currentProjection?.elapsedMilliseconds, sample)
                }
                count += 1
            }
        }
        XCTAssertEqual(count, 2_211)
    }
}
