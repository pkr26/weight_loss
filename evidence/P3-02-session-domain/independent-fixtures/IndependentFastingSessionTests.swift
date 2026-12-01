import DomainTypes
import FastingDomain
import Foundation
import XCTest

final class IndependentFastingSessionTests: XCTestCase {
    private let sessionID = RecordID(rawValue: UUID(uuidString: "00000000-0000-4000-8000-000000000001")!)!
    private let workspaceID = WorkspaceID(rawValue: UUID(uuidString: "00000000-0000-4000-8000-000000000002")!)!
    private func instant(_ millis: Int64) -> Instant { Instant(millisecondsSince1970: millis)! }
    private func start(_ millis: Int64 = 1_000, observed: Int64 = 1_000, target: Int64? = nil) throws -> FastingSession {
        try FastingSession.start(id: sessionID, workspaceID: workspaceID, at: instant(millis), observed: instant(observed), targetSeconds: target)
    }

    func testStartAndTargetChangesPreserveIdentityStartAndOriginalValue() throws {
        let original = try start(target: 3_600)
        XCTAssertEqual(original.id, sessionID); XCTAssertEqual(original.workspaceID, workspaceID)
        XCTAssertEqual(original.startedAt, instant(1_000)); XCTAssertEqual(original.targetSeconds, 3_600)
        XCTAssertEqual(original.state, .active); XCTAssertNil(try original.completedDurationMilliseconds())
        let changed = try original.withTarget(7_200)
        XCTAssertEqual(changed.id, original.id); XCTAssertEqual(changed.workspaceID, original.workspaceID)
        XCTAssertEqual(changed.startedAt, original.startedAt); XCTAssertEqual(changed.targetSeconds, 7_200)
        XCTAssertEqual(original.targetSeconds, 3_600); XCTAssertEqual(original.state, .active)
        let cleared = try changed.withTarget(nil)
        XCTAssertNil(cleared.targetSeconds); XCTAssertEqual(cleared.id, original.id)
        XCTAssertEqual(cleared.startedAt, original.startedAt); XCTAssertEqual(cleared.state, .active)
    }

    func testTargetReachingNeverEndsSessionAndEarlyStopNeedsNoReason() throws {
        let active = try start(target: 3_600)
        let boundary = try active.timer(observed: instant(3_601_000))
        let after = try active.timer(observed: instant(86_401_123))
        XCTAssertEqual(boundary.targetProgress, .reached); XCTAssertEqual(after.targetProgress, .reached)
        XCTAssertEqual(active.state, .active); XCTAssertNil(try active.completedDurationMilliseconds())
        let explicitlyAtTarget = try active.ending(at: instant(3_601_000), observed: instant(3_601_000))
        XCTAssertEqual(try explicitlyAtTarget.completedDurationMilliseconds(), 3_600_000)
        XCTAssertEqual(active.state, .active)
        let early = try active.ending(at: instant(1_001), observed: instant(1_001))
        XCTAssertEqual(early.state, .completed(end: instant(1_001), reason: nil))
        XCTAssertEqual(try early.completedDurationMilliseconds(), 1)
        XCTAssertEqual(early.targetSeconds, 3_600); XCTAssertEqual(early.id, active.id)
        XCTAssertEqual(active.state, .active)
        let noTarget = try start()
        let noTargetEnd = try noTarget.ending(at: instant(1_001), observed: instant(1_001))
        XCTAssertEqual(noTargetEnd.state, .completed(end: instant(1_001), reason: nil))
        XCTAssertNil(noTargetEnd.targetSeconds)
    }

    func testEndIsExplicitWithRecordedTimesAndOptionalReason() throws {
        let active = try start(-1_000, observed: 1_000, target: 99)
        let done = try active.ending(at: instant(1_234), observed: instant(10_000), reason: .wellbeing)
        XCTAssertEqual(done.state, .completed(end: instant(1_234), reason: .wellbeing))
        XCTAssertEqual(try done.completedDurationMilliseconds(), 2_234)
        XCTAssertEqual(done.startedAt, active.startedAt); XCTAssertEqual(done.id, active.id); XCTAssertEqual(done.workspaceID, active.workspaceID)
        XCTAssertEqual(active.state, .active)
        XCTAssertThrowsError(try done.ending(at: instant(2_000), observed: instant(3_000))) { XCTAssertEqual($0 as? FastingSessionError, .alreadyCompleted) }
        XCTAssertThrowsError(try done.withTarget(nil)) { XCTAssertEqual($0 as? FastingSessionError, .alreadyCompleted) }
        XCTAssertThrowsError(try done.timer(observed: instant(3_000))) { XCTAssertEqual($0 as? FastingSessionError, .alreadyCompleted) }
        XCTAssertEqual(done.state, .completed(end: instant(1_234), reason: .wellbeing))
        XCTAssertEqual(try done.completedDurationMilliseconds(), 2_234)
    }

    func testInvalidTimeOrderAndClockRollbackNeverModifySession() throws {
        XCTAssertThrowsError(try start(1_001, observed: 1_000)) { XCTAssertEqual($0 as? FastingSessionError, .startInFuture) }
        let active = try start(target: 10)
        let snapshot = active
        XCTAssertThrowsError(try active.timer(observed: instant(999))) { XCTAssertEqual($0 as? FastingSessionError, .observationBeforeStart) }
        XCTAssertThrowsError(try active.ending(at: instant(1_001), observed: instant(999))) { XCTAssertEqual($0 as? FastingSessionError, .observationBeforeStart) }
        for end in [Int64(999), 1_000] {
            XCTAssertThrowsError(try active.ending(at: instant(end), observed: instant(2_000))) { XCTAssertEqual($0 as? FastingSessionError, .endNotAfterStart) }
        }
        XCTAssertThrowsError(try active.ending(at: instant(2_001), observed: instant(2_000))) { XCTAssertEqual($0 as? FastingSessionError, .endInFuture) }
        XCTAssertEqual(active, snapshot); XCTAssertEqual(active.state, .active)
        let valid = try active.ending(at: instant(2_000), observed: instant(2_000))
        XCTAssertEqual(try valid.completedDurationMilliseconds(), 1_000)
    }

    func testTargetBoundariesAreMathematicalAndRejectedChangesDoNotMutate() throws {
        let zero = try start(target: 0)
        XCTAssertEqual(try zero.timer(observed: instant(1_000)).targetProgress, .reached)
        XCTAssertEqual(zero.state, .active)
        for invalid in [Int64(-1), Int64.min] {
            XCTAssertThrowsError(try start(target: invalid)) { XCTAssertEqual($0 as? FastingSessionError, .invalidTarget) }
            XCTAssertThrowsError(try zero.withTarget(invalid)) { XCTAssertEqual($0 as? FastingSessionError, .invalidTarget) }
        }
        let maxSafe = Int64.max / 1_000
        let large = try zero.withTarget(maxSafe)
        XCTAssertEqual(large.targetSeconds, maxSafe)
        XCTAssertEqual(try large.timer(observed: instant(1_001)).targetProgress, .remaining(milliseconds: maxSafe * 1_000 - 1))
        for overflow in [maxSafe + 1, Int64.max] {
            XCTAssertThrowsError(try start(target: overflow)) { XCTAssertEqual($0 as? FastingSessionError, .arithmeticOverflow) }
            XCTAssertThrowsError(try zero.withTarget(overflow)) { XCTAssertEqual($0 as? FastingSessionError, .arithmeticOverflow) }
        }
        XCTAssertEqual(zero.targetSeconds, 0); XCTAssertEqual(zero.state, .active); XCTAssertEqual(zero.id, sessionID)
    }

    func testMinimumMaximumAndSubsecondDuration() throws {
        let min = Instant.minimumMillisecondsSince1970, max = Instant.maximumMillisecondsSince1970
        let earliest = try start(min, observed: min)
        let one = try earliest.ending(at: instant(min + 1), observed: instant(min + 1))
        XCTAssertEqual(try one.completedDurationMilliseconds(), 1)
        let full = try earliest.ending(at: instant(max), observed: instant(max))
        XCTAssertEqual(try full.completedDurationMilliseconds(), 315_537_897_599_999)
        let latest = try start(max, observed: max)
        XCTAssertThrowsError(try latest.ending(at: instant(max), observed: instant(max))) { XCTAssertEqual($0 as? FastingSessionError, .endNotAfterStart) }
        XCTAssertEqual(latest.state, .active)
    }

    func testCrossingDSTUsesRecordedUTCInstants() throws {
        let formatter = ISO8601DateFormatter(), zone = try XCTUnwrap(TimeZone(identifier: "America/Los_Angeles"))
        var calendar = Calendar(identifier: .gregorian); calendar.timeZone = zone
        let cases = [("2024-03-10T09:30:00Z", "2024-03-10T10:30:00Z", 1, 3), ("2024-11-03T08:30:00Z", "2024-11-03T09:30:00Z", 1, 1)]
        for (first, last, firstHour, lastHour) in cases {
            let from = try XCTUnwrap(formatter.date(from: first)), to = try XCTUnwrap(formatter.date(from: last))
            XCTAssertEqual(calendar.component(.hour, from: from), firstHour); XCTAssertEqual(calendar.component(.hour, from: to), lastHour)
            let startTime = try XCTUnwrap(Instant(date: from)), endTime = try XCTUnwrap(Instant(date: to))
            let active = try FastingSession.start(id: sessionID, workspaceID: workspaceID, at: startTime, observed: startTime)
            let ended = try active.ending(at: endTime, observed: endTime)
            XCTAssertEqual(try ended.completedDurationMilliseconds(), 3_600_000)
        }
    }

    func testRepeatedObservedClockValuesStayStateless() throws {
        let active = try start(target: 10)
        let values: [Int64] = [1_000, 1_001, 21_000, 20_999, 1_001, 1_000]
        let first = try values.map { try active.timer(observed: instant($0)) }
        let second = try values.map { try active.timer(observed: instant($0)) }
        XCTAssertEqual(first, second)
        XCTAssertEqual(first.map(\.elapsedMilliseconds), [0, 1, 20_000, 19_999, 1, 0])
        XCTAssertEqual(active.state, .active)
    }

    func testDeterministicIndependentIntervalOracle() throws {
        for i in 0..<500 {
            let startTime = Int64(-2_000_000) + Int64(i) * 53
            let duration = Int64((i * 7919) % 1_000_000) + 1
            let active = try start(startTime, observed: startTime, target: Int64(i % 5_000))
            let ended = try active.ending(at: instant(startTime + duration), observed: instant(startTime + duration + 1))
            XCTAssertEqual(try ended.completedDurationMilliseconds(), duration)
            XCTAssertEqual(ended.id, sessionID); XCTAssertEqual(ended.workspaceID, workspaceID)
            XCTAssertEqual(ended.startedAt, instant(startTime)); XCTAssertEqual(active.state, .active)
        }
    }
}
