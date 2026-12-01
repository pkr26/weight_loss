import DomainTypes
import FastingDomain
import Foundation
import XCTest

final class FastingTimerProjectionTests: XCTestCase {
    private func instant(_ milliseconds: Int64) -> Instant { Instant(millisecondsSince1970: milliseconds)! }
    private func project(_ start: Int64, _ observed: Int64, target: Int64? = nil) throws -> FastingTimerProjection {
        try FastingTimerProjection.project(start: instant(start), observed: instant(observed), targetSeconds: target)
    }
    func testZeroAndSubsecondElapsedWithoutTarget() throws {
        let zero = try project(1_000, 1_000)
        XCTAssertEqual(zero.elapsedMilliseconds, 0)
        XCTAssertNil(zero.targetProgress)
        let fractional = try project(-500, 251)
        XCTAssertEqual(fractional.elapsedMilliseconds, 751)
        XCTAssertNil(fractional.targetProgress)
    }
    func testTargetBoundariesAndBeyondDoNotStopElapsed() throws {
        let before = try project(10_000, 11_999, target: 2)
        XCTAssertEqual(before.elapsedMilliseconds, 1_999)
        XCTAssertEqual(before.targetProgress, .remaining(milliseconds: 1))
        let at = try project(10_000, 12_000, target: 2)
        XCTAssertEqual(at.targetProgress, .reached)
        XCTAssertEqual(at.elapsedMilliseconds, 2_000)
        let beyond = try project(10_000, 112_001, target: 2)
        XCTAssertEqual(beyond.targetProgress, .reached)
        XCTAssertEqual(beyond.elapsedMilliseconds, 102_001)
        XCTAssertEqual(try project(10_000, 10_000, target: 0).targetProgress, .reached)
    }
    func testBeforeStartAndInvalidTargetsFailExplicitly() {
        XCTAssertThrowsError(try project(10_000, 9_999)) {
            XCTAssertEqual($0 as? TimerProjectionError, .observationBeforeStart)
        }
        XCTAssertThrowsError(try project(10_000, 10_000, target: -1)) {
            XCTAssertEqual($0 as? TimerProjectionError, .invalidTarget)
        }
        XCTAssertThrowsError(try project(10_000, 10_000, target: .max)) {
            XCTAssertEqual($0 as? TimerProjectionError, .arithmeticOverflow)
        }
    }
    func testTimestampAndTargetIntegerBounds() throws {
        let minimum = Instant.minimumMillisecondsSince1970
        let maximum = Instant.maximumMillisecondsSince1970
        XCTAssertEqual(try project(minimum, maximum).elapsedMilliseconds, 315_537_897_599_999)
        let maxSeconds = Int64.max / 1_000
        let nearLimit = try project(0, 1, target: maxSeconds)
        XCTAssertEqual(nearLimit.targetProgress, .remaining(milliseconds: maxSeconds * 1_000 - 1))
        XCTAssertThrowsError(try project(0, 0, target: maxSeconds + 1)) {
            XCTAssertEqual($0 as? TimerProjectionError, .arithmeticOverflow)
        }
    }
    func testRepeatedObservationsAreDerivedFromInstants() throws {
        let first = try project(1_000, 3_000, target: 4)
        XCTAssertEqual(first, try project(1_000, 3_000, target: 4))
        XCTAssertEqual(try project(1_000, 4_000, target: 4).elapsedMilliseconds, 3_000)
        // A prior observation is not an input; this backward change remains after start.
        XCTAssertEqual(try project(1_000, 2_500, target: 4).elapsedMilliseconds, 1_500)
    }
    func testDSTOffsetsRepresentAbsoluteElapsedTime() throws {
        let parser = ISO8601DateFormatter()
        func parse(_ text: String) throws -> Instant {
            let date = try XCTUnwrap(parser.date(from: text))
            return try XCTUnwrap(Instant(date: date))
        }
        // New York spring jump and fall repeated hour are each one real hour.
        let springStart = try parse("2026-03-08T01:30:00-05:00")
        let springEnd = try parse("2026-03-08T03:30:00-04:00")
        let fallStart = try parse("2026-11-01T01:30:00-04:00")
        let fallEnd = try parse("2026-11-01T01:30:00-05:00")
        XCTAssertEqual(try FastingTimerProjection.project(start: springStart, observed: springEnd).elapsedMilliseconds, 3_600_000)
        XCTAssertEqual(try FastingTimerProjection.project(start: fallStart, observed: fallEnd).elapsedMilliseconds, 3_600_000)
        XCTAssertEqual(springStart, try parse("2026-03-08T06:30:00Z"))
        XCTAssertEqual(fallEnd, try parse("2026-11-01T06:30:00Z"))
    }
}
