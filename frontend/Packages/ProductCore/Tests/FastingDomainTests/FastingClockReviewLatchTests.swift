import DomainTypes
import FastingDomain
import Foundation
import XCTest

final class FastingClockReviewLatchTests: XCTestCase {
    private func instant(_ value: Int64) -> Instant { Instant(millisecondsSince1970: value)! }

    func testMonitoringAcceptsEqualAndIncreasingSamplesWithoutAutoEnd() throws {
        let initial = try FastingClockReviewLatch(startedAt: instant(1_000), observed: instant(1_000), targetSeconds: 2)
        XCTAssertEqual(initial.state, .monitoring)
        XCTAssertEqual(initial.lastAccepted?.lastObserved, instant(1_000))
        XCTAssertEqual(initial.currentProjection?.elapsedMilliseconds, 0)
        XCTAssertEqual(try initial.observing(instant(1_000)), initial)
        let reached = try initial.observing(instant(3_000))
        XCTAssertEqual(initial.lastAccepted?.lastObserved, instant(1_000))
        XCTAssertEqual(reached.state, .monitoring)
        XCTAssertEqual(reached.currentProjection?.targetProgress, .reached)
        XCTAssertEqual(reached.currentProjection?.elapsedMilliseconds, 2_000)
        XCTAssertEqual(try reached.observing(instant(4_000)).currentProjection?.elapsedMilliseconds, 3_000)
    }

    func testInitialBeforeStartLatchesWithoutInventingAcceptedSample() throws {
        let latch = try FastingClockReviewLatch(startedAt: instant(1_000), observed: instant(999), targetSeconds: 1)
        XCTAssertEqual(latch.state, .reviewRequired(.observationBeforeStart))
        XCTAssertNil(latch.lastAccepted)
        XCTAssertNil(latch.currentProjection)
        let original = latch
        XCTAssertThrowsError(try latch.observing(instant(5_000))) { XCTAssertEqual($0 as? FastingClockReviewError, .reviewRequired) }
        XCTAssertThrowsError(try latch.withTarget(nil)) { XCTAssertEqual($0 as? FastingClockReviewError, .reviewRequired) }
        XCTAssertEqual(latch, original)
    }

    func testBackwardClockAfterStartLatchesPriorSampleAndCannotClear() throws {
        let accepted = try FastingClockReviewLatch(startedAt: instant(1_000), observed: instant(3_000), targetSeconds: 4)
        let warning = try accepted.observing(instant(2_999))
        XCTAssertEqual(accepted.state, .monitoring)
        XCTAssertEqual(warning.state, .reviewRequired(.backwardClockChange))
        XCTAssertEqual(warning.lastAccepted, accepted.lastAccepted)
        XCTAssertEqual(warning.lastAccepted?.lastObserved, instant(3_000))
        XCTAssertNil(warning.currentProjection)
        let snapshot = warning
        for later in [3_000, 4_000, 100_000] {
            XCTAssertThrowsError(try warning.observing(instant(Int64(later)))) { XCTAssertEqual($0 as? FastingClockReviewError, .reviewRequired) }
        }
        for target: Int64? in [nil, 0, 7, -1, Int64.max] {
            XCTAssertThrowsError(try warning.withTarget(target)) { XCTAssertEqual($0 as? FastingClockReviewError, .reviewRequired) }
        }
        XCTAssertEqual(warning, snapshot)
    }

    func testBeforeStartAfterValidSampleAlsoLatches() throws {
        let accepted = try FastingClockReviewLatch(startedAt: instant(1_000), observed: instant(2_000))
        let warning = try accepted.observing(instant(999))
        XCTAssertEqual(warning.state, .reviewRequired(.observationBeforeStart))
        XCTAssertEqual(warning.lastAccepted, accepted.lastAccepted)
        XCTAssertNil(warning.currentProjection)
        XCTAssertThrowsError(try warning.observing(instant(2_000))) { XCTAssertEqual($0 as? FastingClockReviewError, .reviewRequired) }
    }

    func testInvalidTargetsNeverCreateClockWarningsOrChangeExistingValue() throws {
        let accepted = try FastingClockReviewLatch(startedAt: instant(1_000), observed: instant(2_000), targetSeconds: 2)
        let snapshot = accepted
        XCTAssertThrowsError(try accepted.withTarget(-1)) { XCTAssertEqual($0 as? FastingClockReviewError, .invalidTarget) }
        XCTAssertThrowsError(try accepted.withTarget(Int64.max)) { XCTAssertEqual($0 as? FastingClockReviewError, .arithmeticOverflow) }
        XCTAssertThrowsError(try FastingClockReviewLatch(startedAt: instant(1_000), observed: instant(999), targetSeconds: -1)) {
            XCTAssertEqual($0 as? FastingClockReviewError, .invalidTarget)
        }
        XCTAssertThrowsError(try FastingClockReviewLatch(startedAt: instant(1_000), observed: instant(999), targetSeconds: Int64.max)) {
            XCTAssertEqual($0 as? FastingClockReviewError, .arithmeticOverflow)
        }
        XCTAssertEqual(accepted, snapshot)
        XCTAssertEqual(accepted.state, .monitoring)
        let changed = try accepted.withTarget(1)
        XCTAssertEqual(changed.lastAccepted?.lastObserved, instant(2_000))
        XCTAssertEqual(changed.currentProjection?.targetProgress, .reached)
        XCTAssertEqual(changed.state, .monitoring)
        XCTAssertNil(try changed.withTarget(nil).currentProjection?.targetProgress)
    }

    func testFullRangeAndMaximumBoundary() throws {
        let minimum = instant(Instant.minimumMillisecondsSince1970)
        let maximum = instant(Instant.maximumMillisecondsSince1970)
        let first = try FastingClockReviewLatch(startedAt: minimum, observed: minimum)
        let last = try first.observing(maximum)
        XCTAssertEqual(last.currentProjection?.elapsedMilliseconds, 315_537_897_599_999)
        XCTAssertEqual(try last.observing(maximum), last)
        let warning = try last.observing(instant(Instant.maximumMillisecondsSince1970 - 1))
        XCTAssertEqual(warning.state, .reviewRequired(.backwardClockChange))
        XCTAssertEqual(warning.lastAccepted?.lastObserved, maximum)
        XCTAssertNil(warning.currentProjection)
    }
}
