import DomainTypes
import FastingDomain
import Foundation
import XCTest

final class IndependentClockObservationTests: XCTestCase {
    private func instant(_ millis: Int64) -> Instant { Instant(millisecondsSince1970: millis)! }
    private func observation(start: Int64 = 1_000, observed: Int64 = 1_000, target: Int64? = nil) throws -> FastingClockObservation {
        try FastingClockObservation(startedAt: instant(start), observed: instant(observed), targetSeconds: target)
    }

    func testFirstEqualAndIncreasingObservationsRetainExactMilliseconds() throws {
        let initial = try observation()
        XCTAssertEqual(initial.startedAt, instant(1_000)); XCTAssertEqual(initial.lastObserved, instant(1_000))
        XCTAssertEqual(initial.projection.elapsedMilliseconds, 0); XCTAssertNil(initial.projection.targetProgress)
        let same = try initial.observing(instant(1_000))
        XCTAssertEqual(same, initial)
        let first = try same.observing(instant(1_001))
        let later = try first.observing(instant(2_001))
        XCTAssertEqual(first.lastObserved, instant(1_001)); XCTAssertEqual(first.projection.elapsedMilliseconds, 1)
        XCTAssertEqual(later.lastObserved, instant(2_001)); XCTAssertEqual(later.projection.elapsedMilliseconds, 1_001)
        XCTAssertEqual(initial.lastObserved, instant(1_000))
    }

    func testBeforeStartAndRepeatedBackwardSamplesRejectWithoutStateChange() throws {
        XCTAssertThrowsError(try observation(start: 1_000, observed: 999)) { XCTAssertEqual($0 as? FastingClockObservationError, .observationBeforeStart) }
        let accepted = try observation(observed: 2_000, target: 10)
        let saved = accepted
        for value in [Int64(1_999), 1_500, 1_000] {
            XCTAssertThrowsError(try accepted.observing(instant(value))) { XCTAssertEqual($0 as? FastingClockObservationError, .backwardClockChange) }
            XCTAssertEqual(accepted, saved)
        }
        XCTAssertThrowsError(try accepted.observing(instant(999))) { XCTAssertEqual($0 as? FastingClockObservationError, .observationBeforeStart) }
        XCTAssertEqual(accepted, saved); XCTAssertEqual(accepted.lastObserved, instant(2_000))
        // Caller must pause after review is required; no recovery decision is modeled here.
    }

    func testThresholdNeverAutoEndsSessionAndRollbackCannotLowerAcceptedState() throws {
        let sessionID = RecordID(rawValue: UUID(uuidString: "00000000-0000-4000-8000-000000000001")!)!
        let workspace = WorkspaceID(rawValue: UUID(uuidString: "00000000-0000-4000-8000-000000000002")!)!
        let session = try FastingSession.start(id: sessionID, workspaceID: workspace, at: instant(1_000), observed: instant(1_000), targetSeconds: 1)
        let tracker = try observation(target: 1)
        let almost = try tracker.observing(instant(1_999))
        let reached = try almost.observing(instant(2_000))
        let beyond = try reached.observing(instant(2_001))
        XCTAssertEqual(almost.projection.targetProgress, .remaining(milliseconds: 1))
        XCTAssertEqual(reached.projection.targetProgress, .reached); XCTAssertEqual(beyond.projection.targetProgress, .reached)
        XCTAssertEqual(beyond.projection.elapsedMilliseconds, 1_001)
        XCTAssertEqual(session.state, .active); XCTAssertNil(try session.completedDurationMilliseconds())
        XCTAssertThrowsError(try beyond.observing(instant(1_999))) { XCTAssertEqual($0 as? FastingClockObservationError, .backwardClockChange) }
        XCTAssertEqual(beyond.lastObserved, instant(2_001)); XCTAssertEqual(beyond.projection.targetProgress, .reached)
    }

    func testTargetChangesAndFailuresPreserveAcceptedObservation() throws {
        let initial = try observation(observed: 2_234, target: 10)
        let changed = try initial.withTarget(2)
        XCTAssertEqual(changed.startedAt, initial.startedAt); XCTAssertEqual(changed.lastObserved, initial.lastObserved)
        XCTAssertEqual(changed.targetSeconds, 2); XCTAssertEqual(initial.targetSeconds, 10)
        XCTAssertEqual(changed.projection.elapsedMilliseconds, 1_234); XCTAssertEqual(changed.projection.targetProgress, .remaining(milliseconds: 766))
        let cleared = try changed.withTarget(nil)
        XCTAssertNil(cleared.targetSeconds); XCTAssertNil(cleared.projection.targetProgress); XCTAssertEqual(cleared.lastObserved, changed.lastObserved)
        let zero = try changed.withTarget(0)
        XCTAssertEqual(zero.projection.targetProgress, .reached)
        for value in [Int64(-1), Int64.min] {
            XCTAssertThrowsError(try initial.withTarget(value)) { XCTAssertEqual($0 as? FastingClockObservationError, .invalidTarget) }
            XCTAssertThrowsError(try observation(target: value)) { XCTAssertEqual($0 as? FastingClockObservationError, .invalidTarget) }
        }
        let max = Int64.max / 1_000
        let maximum = try initial.withTarget(max)
        XCTAssertEqual(maximum.projection.targetProgress, .remaining(milliseconds: max * 1_000 - 1_234))
        for value in [max + 1, Int64.max] {
            XCTAssertThrowsError(try initial.withTarget(value)) { XCTAssertEqual($0 as? FastingClockObservationError, .arithmeticOverflow) }
            XCTAssertThrowsError(try observation(target: value)) { XCTAssertEqual($0 as? FastingClockObservationError, .arithmeticOverflow) }
        }
        XCTAssertEqual(initial.lastObserved, instant(2_234)); XCTAssertEqual(initial.projection.elapsedMilliseconds, 1_234)
        XCTAssertEqual(initial.projection.targetProgress, .remaining(milliseconds: 8_766))
    }

    func testMinimumMaximumAndRollbackAtBounds() throws {
        let min = Instant.minimumMillisecondsSince1970, max = Instant.maximumMillisecondsSince1970
        let first = try observation(start: min, observed: min)
        let last = try first.observing(instant(max))
        XCTAssertEqual(last.projection.elapsedMilliseconds, 315_537_897_599_999)
        XCTAssertEqual(last.lastObserved, instant(max))
        XCTAssertThrowsError(try last.observing(instant(max - 1))) { XCTAssertEqual($0 as? FastingClockObservationError, .backwardClockChange) }
        XCTAssertEqual(last.lastObserved, instant(max)); XCTAssertEqual(first.lastObserved, instant(min))
        let latest = try observation(start: max, observed: max)
        XCTAssertEqual(latest.projection.elapsedMilliseconds, 0)
    }

    func testClockErrorDoesNotExposeObservedTimestamp() throws {
        let last: Int64 = 1_723_456_789_876
        let tracker = try observation(start: 1_000, observed: last)
        do { _ = try tracker.observing(instant(last - 1)); XCTFail("rollback accepted") }
        catch {
            XCTAssertEqual(error as? FastingClockObservationError, .backwardClockChange)
            XCTAssertFalse(String(reflecting: error).contains(String(last)))
            XCTAssertFalse(String(reflecting: error).contains(String(last - 1)))
        }
    }

    func testForwardAndUnsampledRollbackCannotBeIdentifiedFromSamplesAlone() throws {
        let previous = try observation(start: 1_000, observed: 1_100)
        let forward = try previous.observing(instant(86_401_100))
        XCTAssertEqual(forward.projection.elapsedMilliseconds, 86_400_100)
        let sameSampleAfterHypotheticalUnobservedRollback = try previous.observing(instant(1_200))
        let sameSampleWithoutHypotheticalRollback = try previous.observing(instant(1_200))
        XCTAssertEqual(sameSampleAfterHypotheticalUnobservedRollback, sameSampleWithoutHypotheticalRollback)
        // No unobserved wall-clock event is supplied to the API; it cannot distinguish these histories.
    }

    func testWarningIsNotLatchedByValueAndCallerMustPause() throws {
        let beforeReview = try observation(start: 1_000, observed: 2_000)
        XCTAssertThrowsError(try beforeReview.observing(instant(1_999))) { XCTAssertEqual($0 as? FastingClockObservationError, .backwardClockChange) }
        // This deliberately demonstrates the integration hazard: if a caller
        // ignores the error, the unchanged value can accept a later sample.
        // Correct callers must pause and obtain a separate recovery decision.
        let improperlyContinued = try beforeReview.observing(instant(2_001))
        XCTAssertEqual(improperlyContinued.lastObserved, instant(2_001))
        XCTAssertEqual(beforeReview.lastObserved, instant(2_000))
    }

    func testDeterministicSamplePairsAgainstLastAcceptedOracle() throws {
        var count = 0
        for previous in stride(from: Int64(0), through: Int64(64), by: 2) {
            for sample in Int64(0)...Int64(64) {
                let value = try observation(start: 10_000, observed: 10_000 + previous, target: 1)
                if sample < previous {
                    XCTAssertThrowsError(try value.observing(instant(10_000 + sample))) { XCTAssertEqual($0 as? FastingClockObservationError, .backwardClockChange) }
                    XCTAssertEqual(value.lastObserved, instant(10_000 + previous))
                } else {
                    let accepted = try value.observing(instant(10_000 + sample))
                    XCTAssertEqual(accepted.lastObserved, instant(10_000 + sample))
                    XCTAssertEqual(accepted.projection.elapsedMilliseconds, sample)
                    XCTAssertEqual(accepted.projection.targetProgress, .remaining(milliseconds: 1_000 - sample))
                }
                count += 1
            }
        }
        XCTAssertEqual(count, 2_145)
    }
}
