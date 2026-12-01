import DomainTypes
import FastingDomain
import Foundation
import XCTest

final class FastingSessionTests: XCTestCase {
    private let id = RecordID(rawValue: UUID(uuidString: "12345678-9abc-4def-8abc-123456789abc")!)!
    private let workspace = WorkspaceID(rawValue: UUID(uuidString: "23456789-abcd-4efa-8bcd-23456789abcd")!)!
    private func instant(_ value: Int64) -> Instant { Instant(millisecondsSince1970: value)! }
    private func start(_ target: Int64? = nil) throws -> FastingSession {
        try FastingSession.start(id: id, workspaceID: workspace, at: instant(10_000), observed: instant(10_000), targetSeconds: target)
    }
    func testExplicitEarlyEndRequiresNoTargetOrReason() throws {
        let session = try start(3_600)
        let finished = try session.ending(at: instant(10_001), observed: instant(10_001))
        XCTAssertEqual(session.state, .active)
        XCTAssertEqual(finished.state, .completed(end: instant(10_001), reason: nil))
        XCTAssertEqual(finished.id, id)
        XCTAssertEqual(finished.workspaceID, workspace)
        XCTAssertEqual(finished.startedAt, instant(10_000))
        XCTAssertEqual(finished.targetSeconds, 3_600)
        XCTAssertEqual(try finished.completedDurationMilliseconds(), 1)
        XCTAssertNil(try session.completedDurationMilliseconds())
        let noTarget = try start().ending(at: instant(11_000), observed: instant(12_000), reason: .wellbeing)
        XCTAssertEqual(noTarget.state, .completed(end: instant(11_000), reason: .wellbeing))
    }
    func testReasonlessLocalStopCanEncodeWithoutInventingAReason() throws {
        let finished = try start(3_600).ending(at: instant(10_001), observed: instant(10_001))
        guard case let .completed(end, reason) = finished.state else { return XCTFail("Expected explicit completion") }
        let payload = FastEndPayload(endAt: end, endReason: reason)
        let data = try JSONEncoder().encode(payload)
        let object = try XCTUnwrap(JSONSerialization.jsonObject(with: data) as? [String: Any])
        XCTAssertNil(object["end_reason"])
        XCTAssertNil(try JSONDecoder().decode(FastEndPayload.self, from: data).endReason)
    }
    func testTargetChangePreservesIdentityAndTargetDoesNotEndSession() throws {
        let initial = try start(2)
        let changed = try initial.withTarget(1)
        XCTAssertEqual(initial.targetSeconds, 2)
        XCTAssertEqual(changed.id, initial.id)
        XCTAssertEqual(changed.workspaceID, initial.workspaceID)
        XCTAssertEqual(changed.startedAt, initial.startedAt)
        XCTAssertEqual(changed.targetSeconds, 1)
        XCTAssertEqual(try changed.timer(observed: instant(11_000)).targetProgress, .reached)
        XCTAssertEqual(changed.state, .active)
        XCTAssertNil(try changed.completedDurationMilliseconds())
        let cleared = try changed.withTarget(nil)
        XCTAssertNil(cleared.targetSeconds)
        XCTAssertNil(try cleared.timer(observed: instant(11_000)).targetProgress)
        XCTAssertEqual(try changed.withTarget(0).timer(observed: instant(10_000)).targetProgress, .reached)
    }
    func testInvalidStartsAndTargetsAreRejectedWithoutChangingExistingValue() throws {
        XCTAssertThrowsError(try FastingSession.start(id: id, workspaceID: workspace, at: instant(10_001), observed: instant(10_000))) {
            XCTAssertEqual($0 as? FastingSessionError, .startInFuture)
        }
        XCTAssertThrowsError(try start(-1)) { XCTAssertEqual($0 as? FastingSessionError, .invalidTarget) }
        XCTAssertThrowsError(try start(Int64.max)) { XCTAssertEqual($0 as? FastingSessionError, .arithmeticOverflow) }
        let session = try start(42)
        let original = session
        XCTAssertThrowsError(try session.withTarget(-1)) { XCTAssertEqual($0 as? FastingSessionError, .invalidTarget) }
        XCTAssertThrowsError(try session.withTarget(Int64.max)) { XCTAssertEqual($0 as? FastingSessionError, .arithmeticOverflow) }
        XCTAssertEqual(try session.withTarget(Int64.max / 1_000).targetSeconds, Int64.max / 1_000)
        XCTAssertEqual(session, original)
    }
    func testPriorObservationsAreNotStoredForClockRollbackDetection() throws {
        let session = try start()
        XCTAssertEqual(try session.timer(observed: instant(13_000)).elapsedMilliseconds, 3_000)
        XCTAssertEqual(try session.timer(observed: instant(12_000)).elapsedMilliseconds, 2_000)
        XCTAssertEqual(session.state, .active)
        XCTAssertEqual(session.startedAt, instant(10_000))
    }
    func testInvalidEndAndClockRollbackNeverChangeOriginal() throws {
        let session = try start(); let original = session
        XCTAssertThrowsError(try session.timer(observed: instant(9_999))) {
            XCTAssertEqual($0 as? FastingSessionError, .observationBeforeStart)
        }
        XCTAssertThrowsError(try session.ending(at: instant(10_001), observed: instant(9_999))) {
            XCTAssertEqual($0 as? FastingSessionError, .observationBeforeStart)
        }
        for end in [9_999, 10_000] {
            XCTAssertThrowsError(try session.ending(at: instant(Int64(end)), observed: instant(12_000))) {
                XCTAssertEqual($0 as? FastingSessionError, .endNotAfterStart)
            }
        }
        XCTAssertThrowsError(try session.ending(at: instant(12_001), observed: instant(12_000))) {
            XCTAssertEqual($0 as? FastingSessionError, .endInFuture)
        }
        XCTAssertEqual(session, original)
    }
    func testCompletedSessionRejectsRepeatedEndAndTargetChanges() throws {
        let session = try start(1)
        let finished = try session.ending(at: instant(10_500), observed: instant(11_000), reason: .choseToEat)
        let original = finished
        XCTAssertThrowsError(try finished.ending(at: instant(10_500), observed: instant(11_000), reason: .choseToEat)) {
            XCTAssertEqual($0 as? FastingSessionError, .alreadyCompleted)
        }
        XCTAssertThrowsError(try finished.withTarget(2)) { XCTAssertEqual($0 as? FastingSessionError, .alreadyCompleted) }
        XCTAssertThrowsError(try finished.timer(observed: instant(11_000))) { XCTAssertEqual($0 as? FastingSessionError, .alreadyCompleted) }
        XCTAssertEqual(finished, original)
        XCTAssertEqual(try finished.completedDurationMilliseconds(), 500)
    }
    func testDurationUsesInstantsAcrossDSTAndFullSupportedRange() throws {
        let formatter = ISO8601DateFormatter()
        let before = try XCTUnwrap(formatter.date(from: "2026-03-08T01:30:00-05:00"))
        let after = try XCTUnwrap(formatter.date(from: "2026-03-08T03:30:00-04:00"))
        let beforeInstant = try XCTUnwrap(Instant(date: before)); let afterInstant = try XCTUnwrap(Instant(date: after))
        let spring = try FastingSession.start(id: id, workspaceID: workspace, at: beforeInstant, observed: beforeInstant)
        let completed = try spring.ending(at: afterInstant, observed: afterInstant)
        XCTAssertEqual(try completed.completedDurationMilliseconds(), 3_600_000)
        let minimum = instant(Instant.minimumMillisecondsSince1970)
        let maximum = instant(Instant.maximumMillisecondsSince1970)
        let long = try FastingSession.start(id: id, workspaceID: workspace, at: minimum, observed: minimum)
        XCTAssertEqual(try long.ending(at: maximum, observed: maximum).completedDurationMilliseconds(), 315_537_897_599_999)
    }
}
