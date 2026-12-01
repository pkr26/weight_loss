import DomainTypes
import FastingDomain
import Foundation
import XCTest

final class IndependentTimerProjectionTests: XCTestCase {
    private func instant(_ millis: Int64) -> Instant { Instant(millisecondsSince1970: millis)! }

    func testStartAndMillisecondPrecisionAcrossUnixEpoch() throws {
        let start = instant(-1)
        let atStart = try FastingTimerProjection.project(start: start, observed: start)
        XCTAssertEqual(atStart.elapsedMilliseconds, 0)
        XCTAssertNil(atStart.targetProgress)
        let one = try FastingTimerProjection.project(start: start, observed: instant(0))
        let two = try FastingTimerProjection.project(start: start, observed: instant(1))
        XCTAssertEqual(one.elapsedMilliseconds, 1)
        XCTAssertEqual(two.elapsedMilliseconds, 2)
        XCTAssertThrowsError(try FastingTimerProjection.project(start: start, observed: instant(-2))) { error in
            XCTAssertEqual(error as? TimerProjectionError, .observationBeforeStart)
        }
    }

    func testTargetBoundaryAndFarBeyondNeverClampElapsed() throws {
        let start = instant(1_700_000_000_000)
        let target: Int64 = 3_600
        let prior = try FastingTimerProjection.project(start: start, observed: instant(start.millisecondsSince1970 + 3_599_999), targetSeconds: target)
        let exact = try FastingTimerProjection.project(start: start, observed: instant(start.millisecondsSince1970 + 3_600_000), targetSeconds: target)
        let after = try FastingTimerProjection.project(start: start, observed: instant(start.millisecondsSince1970 + 3_600_001), targetSeconds: target)
        let muchLater = try FastingTimerProjection.project(start: start, observed: instant(start.millisecondsSince1970 + 86_400_123), targetSeconds: target)
        XCTAssertEqual(prior.elapsedMilliseconds, 3_599_999); XCTAssertEqual(prior.targetProgress, .remaining(milliseconds: 1))
        XCTAssertEqual(exact.elapsedMilliseconds, 3_600_000); XCTAssertEqual(exact.targetProgress, .reached)
        XCTAssertEqual(after.elapsedMilliseconds, 3_600_001); XCTAssertEqual(after.targetProgress, .reached)
        XCTAssertEqual(muchLater.elapsedMilliseconds, 86_400_123); XCTAssertEqual(muchLater.targetProgress, .reached)
        // A reached projection is still only a value, with no session-ending operation.
    }

    func testOptionalZeroNegativeAndOverflowTargets() throws {
        let start = instant(100_000), later = instant(100_001)
        let missing = try FastingTimerProjection.project(start: start, observed: later, targetSeconds: nil)
        XCTAssertEqual(missing.elapsedMilliseconds, 1); XCTAssertNil(missing.targetProgress)
        let zero = try FastingTimerProjection.project(start: start, observed: start, targetSeconds: 0)
        XCTAssertEqual(zero.targetProgress, .reached)
        for value in [Int64(-1), Int64.min] {
            XCTAssertThrowsError(try FastingTimerProjection.project(start: start, observed: later, targetSeconds: value)) { error in
                XCTAssertEqual(error as? TimerProjectionError, .invalidTarget)
            }
        }
        let largestSafe = Int64.max / 1_000
        let large = try FastingTimerProjection.project(start: start, observed: later, targetSeconds: largestSafe)
        XCTAssertEqual(large.targetProgress, .remaining(milliseconds: largestSafe * 1_000 - 1))
        for value in [largestSafe + 1, Int64.max] {
            XCTAssertThrowsError(try FastingTimerProjection.project(start: start, observed: later, targetSeconds: value)) { error in
                XCTAssertEqual(error as? TimerProjectionError, .arithmeticOverflow)
            }
        }
    }

    func testInstantBoundsAndFullSupportedSpan() throws {
        let min = Instant.minimumMillisecondsSince1970, max = Instant.maximumMillisecondsSince1970
        XCTAssertNil(Instant(millisecondsSince1970: min - 1)); XCTAssertNil(Instant(millisecondsSince1970: max + 1))
        let full = try FastingTimerProjection.project(start: instant(min), observed: instant(max))
        XCTAssertEqual(full.elapsedMilliseconds, 315_537_897_599_999)
        XCTAssertNil(full.targetProgress)
        let last = try FastingTimerProjection.project(start: instant(max), observed: instant(max), targetSeconds: 1)
        XCTAssertEqual(last.elapsedMilliseconds, 0); XCTAssertEqual(last.targetProgress, .remaining(milliseconds: 1_000))
        XCTAssertThrowsError(try FastingTimerProjection.project(start: instant(max), observed: instant(min))) { error in
            XCTAssertEqual(error as? TimerProjectionError, .observationBeforeStart)
        }
    }

    func testRepeatedObservationsAreStatelessIncludingClockReversalAfterStart() throws {
        let start = instant(10_000)
        let observations: [Int64] = [10_000, 10_001, 25_000, 24_999, 10_001, 10_000]
        let first = try observations.map { try FastingTimerProjection.project(start: start, observed: instant($0), targetSeconds: 10) }
        let second = try observations.map { try FastingTimerProjection.project(start: start, observed: instant($0), targetSeconds: 10) }
        XCTAssertEqual(first, second)
        XCTAssertEqual(first.map(\.elapsedMilliseconds), [0, 1, 15_000, 14_999, 1, 0])
        XCTAssertEqual(first[2].targetProgress, .reached)
        XCTAssertEqual(first[4].targetProgress, .remaining(milliseconds: 9_999))
        // A backwards wall clock that remains after start is not detectable by this stateless API.
    }

    func testDSTSpringAndFallUseAbsoluteUTCInstants() throws {
        let formatter = ISO8601DateFormatter()
        let zone = try XCTUnwrap(TimeZone(identifier: "America/Los_Angeles"))
        var calendar = Calendar(identifier: .gregorian); calendar.timeZone = zone
        let cases = [
            ("2024-03-10T09:30:00Z", "2024-03-10T10:30:00Z", 1, 3, -28_800, -25_200),
            ("2024-11-03T08:30:00Z", "2024-11-03T09:30:00Z", 1, 1, -25_200, -28_800)
        ]
        for (a, b, aHour, bHour, aOffset, bOffset) in cases {
            let from = try XCTUnwrap(formatter.date(from: a)), to = try XCTUnwrap(formatter.date(from: b))
            XCTAssertEqual(calendar.component(.hour, from: from), aHour); XCTAssertEqual(calendar.component(.hour, from: to), bHour)
            XCTAssertEqual(zone.secondsFromGMT(for: from), aOffset); XCTAssertEqual(zone.secondsFromGMT(for: to), bOffset)
            let projection = try FastingTimerProjection.project(start: XCTUnwrap(Instant(date: from)), observed: XCTUnwrap(Instant(date: to)), targetSeconds: 3_600)
            XCTAssertEqual(projection.elapsedMilliseconds, 3_600_000); XCTAssertEqual(projection.targetProgress, .reached)
        }
    }

    func testDeterministicPairsAgainstArithmeticOracle() throws {
        for i in 0..<1_000 {
            let delta = Int64((i * 7919) % 1_000_001)
            let target = Int64((i * 53) % 1_001)
            let start = Int64(-1_000_000_000) + Int64(i) * 173
            let projection = try FastingTimerProjection.project(start: instant(start), observed: instant(start + delta), targetSeconds: target)
            XCTAssertEqual(projection.elapsedMilliseconds, delta)
            let expected: TimerTargetProgress = delta >= target * 1_000 ? .reached : .remaining(milliseconds: target * 1_000 - delta)
            XCTAssertEqual(projection.targetProgress, expected)
        }
    }
}
