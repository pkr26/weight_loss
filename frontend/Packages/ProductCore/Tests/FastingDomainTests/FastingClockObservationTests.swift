import DomainTypes
import FastingDomain
import Foundation
import XCTest

final class FastingClockObservationTests: XCTestCase {
    private func instant(_ value: Int64) -> Instant { Instant(millisecondsSince1970: value)! }
    func testEqualAndIncreasingSamplesPreserveStartAndPrecision() throws {
        let initial = try FastingClockObservation(startedAt: instant(1_000), observed: instant(1_000), targetSeconds: 2)
        XCTAssertEqual(initial.lastObserved, instant(1_000))
        XCTAssertEqual(initial.projection.elapsedMilliseconds, 0)
        XCTAssertEqual(initial.projection.targetProgress, .remaining(milliseconds: 2_000))
        XCTAssertEqual(try initial.observing(instant(1_000)), initial)
        let later = try initial.observing(instant(1_999))
        XCTAssertEqual(initial.lastObserved, instant(1_000))
        XCTAssertEqual(later.startedAt, instant(1_000))
        XCTAssertEqual(later.lastObserved, instant(1_999))
        XCTAssertEqual(later.projection.elapsedMilliseconds, 999)
        XCTAssertEqual(later.projection.targetProgress, .remaining(milliseconds: 1_001))
    }
    func testSampledBackwardClockChangesRequireReviewWithoutMutation() throws {
        let accepted = try FastingClockObservation(startedAt: instant(1_000), observed: instant(3_000), targetSeconds: 4)
        let snapshot = accepted
        XCTAssertThrowsError(try accepted.observing(instant(2_999))) {
            XCTAssertEqual($0 as? FastingClockObservationError, .backwardClockChange)
        }
        XCTAssertThrowsError(try accepted.observing(instant(999))) {
            XCTAssertEqual($0 as? FastingClockObservationError, .observationBeforeStart)
        }
        XCTAssertEqual(accepted, snapshot)
        XCTAssertEqual(accepted.lastObserved, instant(3_000))
        XCTAssertThrowsError(try FastingClockObservation(startedAt: instant(1_000), observed: instant(999))) {
            XCTAssertEqual($0 as? FastingClockObservationError, .observationBeforeStart)
        }
    }
    func testTargetChangePreservesObservationAndCannotHideBackwardSample() throws {
        let accepted = try FastingClockObservation(startedAt: instant(1_000), observed: instant(2_500), targetSeconds: 2)
        let changed = try accepted.withTarget(1)
        XCTAssertEqual(changed.lastObserved, accepted.lastObserved)
        XCTAssertEqual(changed.startedAt, accepted.startedAt)
        XCTAssertEqual(changed.projection.targetProgress, .reached)
        XCTAssertEqual(changed.projection.elapsedMilliseconds, 1_500)
        XCTAssertEqual(accepted.projection.targetProgress, .remaining(milliseconds: 500))
        XCTAssertThrowsError(try changed.observing(instant(2_499))) {
            XCTAssertEqual($0 as? FastingClockObservationError, .backwardClockChange)
        }
        let cleared = try changed.withTarget(nil)
        XCTAssertNil(cleared.projection.targetProgress)
        XCTAssertEqual(cleared.lastObserved, changed.lastObserved)
        XCTAssertEqual(try cleared.withTarget(0).projection.targetProgress, .reached)
    }
    func testInvalidTargetAndOverflowNeverChangePriorState() throws {
        let accepted = try FastingClockObservation(startedAt: instant(0), observed: instant(1), targetSeconds: 1)
        let snapshot = accepted
        XCTAssertThrowsError(try accepted.withTarget(-1)) { XCTAssertEqual($0 as? FastingClockObservationError, .invalidTarget) }
        XCTAssertThrowsError(try accepted.withTarget(Int64.max)) { XCTAssertEqual($0 as? FastingClockObservationError, .arithmeticOverflow) }
        XCTAssertThrowsError(try FastingClockObservation(startedAt: instant(0), observed: instant(0), targetSeconds: Int64.max)) {
            XCTAssertEqual($0 as? FastingClockObservationError, .arithmeticOverflow)
        }
        XCTAssertEqual(accepted, snapshot)
        let maximum = Int64.max / 1_000
        XCTAssertEqual(try accepted.withTarget(maximum).targetSeconds, maximum)
    }
    func testTargetBoundaryAndForwardSamplesDoNotEndOrRewriteTime() throws {
        let initial = try FastingClockObservation(startedAt: instant(100), observed: instant(2_099), targetSeconds: 2)
        XCTAssertEqual(initial.projection.targetProgress, .remaining(milliseconds: 1))
        let reached = try initial.observing(instant(2_100))
        XCTAssertEqual(reached.projection.targetProgress, .reached)
        let later = try reached.observing(instant(102_100))
        XCTAssertEqual(later.lastObserved, instant(102_100))
        XCTAssertEqual(later.projection.elapsedMilliseconds, 102_000)
        XCTAssertEqual(later.projection.targetProgress, .reached)
        // Large forward changes are accepted; samples alone cannot diagnose them.
    }
    func testFullInstantRangeAndMaximumBackwardSample() throws {
        let minimum = instant(Instant.minimumMillisecondsSince1970)
        let maximum = instant(Instant.maximumMillisecondsSince1970)
        let first = try FastingClockObservation(startedAt: minimum, observed: minimum)
        let last = try first.observing(maximum)
        XCTAssertEqual(last.projection.elapsedMilliseconds, 315_537_897_599_999)
        XCTAssertEqual(try last.observing(maximum), last)
        XCTAssertThrowsError(try last.observing(instant(Instant.maximumMillisecondsSince1970 - 1))) {
            XCTAssertEqual($0 as? FastingClockObservationError, .backwardClockChange)
        }
        XCTAssertEqual(last.lastObserved, maximum)
    }
}
