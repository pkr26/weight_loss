import DomainTypes
import FastingDomain
import Foundation
import XCTest
@testable import RunningTimerFeature

final class RunningTimerPresentationTests: XCTestCase {
    private func projection(_ elapsed: Int64, target: Int64? = nil) throws -> FastingTimerProjection {
        let start = Instant(millisecondsSince1970: 0)!
        let observed = Instant(millisecondsSince1970: elapsed)!
        return try FastingTimerProjection.project(start: start, observed: observed, targetSeconds: target)
    }

    func testElapsedAndRemainingAreDerivedFromProvidedProjection() throws {
        let value = try projection(1_001, target: 3)
        XCTAssertEqual(TimerContent(state: .running(projection: value, mode: .elapsed)),
                       .duration(milliseconds: 1_001, mode: .elapsed, targetReached: false))
        XCTAssertEqual(TimerContent(state: .running(projection: value, mode: .remaining)),
                       .duration(milliseconds: 1_999, mode: .remaining, targetReached: false))
    }

    func testNoTargetNeverInventsRemainingZero() throws {
        let value = try projection(9_000)
        XCTAssertEqual(TimerContent(state: .running(projection: value, mode: .remaining)), .remainingUnavailable)
        XCTAssertEqual(TimerContent(state: .running(projection: value, mode: .elapsed)),
                       .duration(milliseconds: 9_000, mode: .elapsed, targetReached: false))
        XCTAssertEqual(TimerContent(state: .clockReview), .clockReview)
    }

    func testReachedIsNeutralAndElapsedContinuesAfterTarget() throws {
        let value = try projection(4_500, target: 2)
        XCTAssertEqual(TimerContent(state: .running(projection: value, mode: .elapsed)),
                       .duration(milliseconds: 4_500, mode: .elapsed, targetReached: true))
        XCTAssertEqual(TimerContent(state: .running(projection: value, mode: .remaining)),
                       .duration(milliseconds: 0, mode: .remaining, targetReached: true))
    }

    func testDurationRoundingAndMaximumNeverOverflow() {
        XCTAssertEqual(TimerDurationFormatter.seconds(milliseconds: 1, mode: .elapsed), 0)
        XCTAssertEqual(TimerDurationFormatter.seconds(milliseconds: 1, mode: .remaining), 1)
        XCTAssertEqual(TimerDurationFormatter.seconds(milliseconds: 1_000, mode: .remaining), 1)
        XCTAssertEqual(TimerDurationFormatter.seconds(milliseconds: 1_001, mode: .remaining), 2)
        XCTAssertEqual(TimerDurationFormatter.seconds(milliseconds: Int64.max, mode: .remaining), 9_223_372_036_854_776)
    }

    func testAccessibleUnitsAreLocalizedAndPluralized() {
        let english = Locale(identifier: "en_US")
        XCTAssertEqual(TimerDurationFormatter.text(milliseconds: 1_000, mode: .elapsed, locale: english, wide: true), "1 second")
        XCTAssertEqual(TimerDurationFormatter.text(milliseconds: 2_000, mode: .elapsed, locale: english, wide: true), "2 seconds")
        XCTAssertEqual(TimerDurationFormatter.text(milliseconds: 3_661_000, mode: .elapsed, locale: english, wide: true), "1 hour, 1 minute, 1 second")
        let french = TimerDurationFormatter.text(milliseconds: 2_000, mode: .elapsed, locale: Locale(identifier: "fr_FR"), wide: true)
        XCTAssertTrue(french.contains("seconde"))
    }
}
