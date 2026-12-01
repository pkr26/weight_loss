import DomainTypes
import FastingDomain
import Foundation
import XCTest
@testable import RunningTimerFeature

final class IndependentRunningTimerPresentationTests: XCTestCase {
    private func projection(_ elapsed: Int64, target: Int64? = nil) throws -> FastingTimerProjection {
        try FastingTimerProjection.project(start: Instant(millisecondsSince1970: 0)!,
            observed: Instant(millisecondsSince1970: elapsed)!, targetSeconds: target)
    }
    func testElapsedFloorsAndRemainingCeilsAtMillisecondBoundaries() {
        XCTAssertEqual(TimerDurationFormatter.seconds(milliseconds: 0, mode: .elapsed), 0)
        XCTAssertEqual(TimerDurationFormatter.seconds(milliseconds: 999, mode: .elapsed), 0)
        XCTAssertEqual(TimerDurationFormatter.seconds(milliseconds: 1_001, mode: .elapsed), 1)
        XCTAssertEqual(TimerDurationFormatter.seconds(milliseconds: 1, mode: .remaining), 1)
        XCTAssertEqual(TimerDurationFormatter.seconds(milliseconds: 1_000, mode: .remaining), 1)
        XCTAssertEqual(TimerDurationFormatter.seconds(milliseconds: 1_001, mode: .remaining), 2)
        XCTAssertEqual(TimerDurationFormatter.seconds(milliseconds: Int64.max, mode: .remaining), Int64.max / 1_000 + 1)
    }
    func testZeroDurationStillHasAnnouncedUnits() {
        let text = TimerDurationFormatter.text(milliseconds: 0, mode: .remaining, locale: Locale(identifier: "en_US"), wide: true)
        XCTAssertFalse(text.isEmpty)
        XCTAssertTrue(text.localizedCaseInsensitiveContains("second"), text)
    }
    func testMissingTargetIsNotZeroAndReachedDoesNotLoseElapsedValue() throws {
        let missing = try projection(12_345)
        XCTAssertEqual(TimerContent(state: .running(projection: missing, mode: .remaining)), .remainingUnavailable)
        XCTAssertEqual(TimerContent(state: .running(projection: missing, mode: .elapsed)), .duration(milliseconds: 12_345, mode: .elapsed, targetReached: false))
        let reached = try projection(3_601_234, target: 3_600)
        XCTAssertEqual(TimerContent(state: .running(projection: reached, mode: .elapsed)), .duration(milliseconds: 3_601_234, mode: .elapsed, targetReached: true))
        XCTAssertEqual(TimerContent(state: .running(projection: reached, mode: .remaining)), .duration(milliseconds: 0, mode: .remaining, targetReached: true))
        XCTAssertEqual(TimerContent(state: .clockReview), .clockReview)
    }
    func testDurationUnitsRespectRequestedLocale() {
        let english = TimerDurationFormatter.text(milliseconds: 5_400_000, mode: .elapsed, locale: Locale(identifier: "en_US"), wide: true).lowercased()
        let french = TimerDurationFormatter.text(milliseconds: 5_400_000, mode: .elapsed, locale: Locale(identifier: "fr_FR"), wide: true).lowercased()
        XCTAssertTrue(english.contains("hour")); XCTAssertTrue(english.contains("minute"))
        XCTAssertTrue(french.contains("heure")); XCTAssertTrue(french.contains("minute"))
    }
}
