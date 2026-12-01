import DomainTypes
import FastingDomain
import Foundation
import XCTest

final class FastingHistoryCorrectionTests: XCTestCase {
    private let workspace = WorkspaceID(rawValue: UUID(uuidString: "23456789-abcd-4efa-8bcd-23456789abcd")!)!
    private func instant(_ value: Int64) -> Instant { Instant(millisecondsSince1970: value)! }
    private func active(_ start: Int64, target: Int64? = nil, workspace: WorkspaceID? = nil) throws -> FastingSession {
        try FastingSession.start(id: RecordID(rawValue: UUID())!, workspaceID: workspace ?? self.workspace,
                                 at: instant(start), observed: instant(start), targetSeconds: target)
    }
    private func completed(_ start: Int64, _ end: Int64, target: Int64? = nil, reason: FastEndReason? = nil) throws -> FastingSession {
        try active(start, target: target).ending(at: instant(end), observed: instant(end), reason: reason)
    }
    private func correction(_ expected: FastingSession, _ proposal: FastingHistoryCorrectionProposal) -> FastingHistoryCorrection {
        FastingHistoryCorrection(expected: expected, proposal: proposal)
    }
    func testCompletedCorrectionPreservesIdentityTargetAndOptionalReason() throws {
        for reason: FastEndReason? in [nil, .wellbeing] {
            let original = try completed(10_000, 15_000, target: 3_600, reason: reason)
            let history = try FastingSessionHistory(workspaceID: workspace, sessions: [original])
            let result = try history.applying(correction(original, .completedInterval(start: instant(11_000), end: instant(16_000))), observed: instant(20_000))
            let updated = try XCTUnwrap(result.sessions.first)
            XCTAssertEqual(updated.id, original.id); XCTAssertEqual(updated.workspaceID, original.workspaceID)
            XCTAssertEqual(updated.targetSeconds, original.targetSeconds)
            XCTAssertEqual(updated.startedAt, instant(11_000)); XCTAssertEqual(updated.state, .completed(end: instant(16_000), reason: reason))
            XCTAssertEqual(try updated.completedDurationMilliseconds(), 5_000)
            XCTAssertEqual(history.sessions, [original])
        }
    }
    func testActiveStartCorrectionRemainsActiveAndRevalidatesHistory() throws {
        let prior = try completed(0, 10_000)
        let running = try active(20_000, target: 60)
        let history = try FastingSessionHistory(workspaceID: workspace, sessions: [running, prior])
        for newStart in [Int64(10_000), 15_000, 25_000] {
            let result = try history.applying(correction(running, .activeStart(instant(newStart))), observed: instant(30_000))
            XCTAssertEqual(result.sessions[0].state, .active); XCTAssertEqual(result.sessions[0].startedAt, instant(newStart))
            XCTAssertEqual(result.sessions[0].id, running.id); XCTAssertEqual(result.sessions[0].targetSeconds, running.targetSeconds)
            XCTAssertEqual(result.sessions[1], prior); XCTAssertEqual(history.sessions, [running, prior])
        }
        XCTAssertThrowsError(try history.applying(correction(running, .activeStart(instant(9_999))), observed: instant(30_000))) {
            XCTAssertEqual($0 as? FastingSessionHistoryError, .overlappingIntervals)
        }
        XCTAssertEqual(history.sessions, [running, prior])
    }
    func testStaleMissingForeignAndWrongKindRejectWithoutChanges() throws {
        let original = try completed(1_000, 2_000), other = try completed(3_000, 4_000)
        let history = try FastingSessionHistory(workspaceID: workspace, sessions: [original])
        XCTAssertThrowsError(try history.applying(correction(other, .completedInterval(start: instant(3_000), end: instant(4_000))), observed: instant(5_000))) {
            XCTAssertEqual($0 as? FastingHistoryCorrectionError, .missingSession)
        }
        let foreign = try active(1_000, workspace: WorkspaceID(rawValue: UUID())!)
        XCTAssertThrowsError(try history.applying(correction(foreign, .activeStart(instant(1_000))), observed: instant(5_000))) {
            XCTAssertEqual($0 as? FastingHistoryCorrectionError, .foreignWorkspace)
        }
        let changed = try history.applying(correction(original, .completedInterval(start: instant(1_100), end: instant(2_000))), observed: instant(5_000))
        XCTAssertThrowsError(try changed.applying(correction(original, .completedInterval(start: instant(1_200), end: instant(2_000))), observed: instant(5_000))) {
            XCTAssertEqual($0 as? FastingHistoryCorrectionError, .staleSession)
        }
        XCTAssertThrowsError(try history.applying(correction(original, .activeStart(instant(1_100))), observed: instant(5_000))) {
            XCTAssertEqual($0 as? FastingHistoryCorrectionError, .wrongSessionState)
        }
        let running = try active(10_000)
        let activeHistory = try FastingSessionHistory(workspaceID: workspace, sessions: [running])
        XCTAssertThrowsError(try activeHistory.applying(correction(running, .completedInterval(start: instant(10_000), end: instant(11_000))), observed: instant(12_000))) {
            XCTAssertEqual($0 as? FastingHistoryCorrectionError, .wrongSessionState)
        }
        XCTAssertEqual(history.sessions, [original]); XCTAssertEqual(activeHistory.sessions, [running])
    }
    func testTimeErrorsAndNeighborOverlapsNeverClipOrModify() throws {
        let first = try completed(0, 10), middle = try completed(20, 30), last = try active(40)
        let history = try FastingSessionHistory(workspaceID: workspace, sessions: [middle, last, first])
        let snapshot = history
        let failures: [(Int64, Int64, Int64, FastingSessionError)] = [
            (51, 52, 50, .startInFuture), (20, 20, 50, .endNotAfterStart),
            (20, 19, 50, .endNotAfterStart), (20, 51, 50, .endInFuture)
        ]
        for (start, end, observed, error) in failures {
            XCTAssertThrowsError(try history.applying(correction(middle, .completedInterval(start: instant(start), end: instant(end))), observed: instant(observed))) {
                XCTAssertEqual($0 as? FastingSessionError, error)
            }
            XCTAssertEqual(history, snapshot)
        }
        for (start, end): (Int64, Int64) in [(9, 20), (30, 41), (40, 41)] {
            XCTAssertThrowsError(try history.applying(correction(middle, .completedInterval(start: instant(start), end: instant(end))), observed: instant(50))) {
                XCTAssertEqual($0 as? FastingSessionHistoryError, .overlappingIntervals)
            }
            XCTAssertEqual(history, snapshot)
        }
        let adjacent = try history.applying(correction(middle, .completedInterval(start: instant(10), end: instant(40))), observed: instant(50))
        XCTAssertEqual(adjacent.sessions[0].startedAt, instant(10)); XCTAssertEqual(adjacent.sessions[0].state, .completed(end: instant(40), reason: nil))
        XCTAssertEqual(adjacent.sessions[1], last); XCTAssertEqual(adjacent.sessions[2], first)
    }
    func testTargetEndMustFitSupportedInstantAndCanEqualMaximum() throws {
        let max = Instant.maximumMillisecondsSince1970
        let original = try active(max - 2_000, target: 1)
        let history = try FastingSessionHistory(workspaceID: workspace, sessions: [original])
        let exact = try history.applying(correction(original, .activeStart(instant(max - 1_000))), observed: instant(max))
        XCTAssertEqual(exact.sessions[0].startedAt, instant(max - 1_000))
        XCTAssertThrowsError(try history.applying(correction(original, .activeStart(instant(max - 999))), observed: instant(max))) {
            XCTAssertEqual($0 as? FastingHistoryCorrectionError, .targetEndOutOfRange)
        }
        let huge = try active(0, target: Int64.max / 1_000)
        let hugeHistory = try FastingSessionHistory(workspaceID: workspace, sessions: [huge])
        XCTAssertThrowsError(try hugeHistory.applying(correction(huge, .activeStart(instant(1))), observed: instant(1))) {
            XCTAssertEqual($0 as? FastingHistoryCorrectionError, .targetEndOutOfRange)
        }
        XCTAssertThrowsError(try hugeHistory.applying(correction(huge, .activeStart(instant(1_000))), observed: instant(1_000))) {
            XCTAssertEqual($0 as? FastingHistoryCorrectionError, .targetEndOutOfRange)
        }
        XCTAssertEqual(history.sessions, [original]); XCTAssertEqual(hugeHistory.sessions, [huge])
    }
    func testExplicitRepairCanReplaceAnExistingFutureTimestamp() throws {
        let old = try completed(10_000, 20_000)
        let history = try FastingSessionHistory(workspaceID: workspace, sessions: [old])
        let fixed = try history.applying(correction(old, .completedInterval(start: instant(1_000), end: instant(14_000))), observed: instant(15_000))
        XCTAssertEqual(fixed.sessions[0].state, .completed(end: instant(14_000), reason: nil))
        let running = try active(10_000)
        let activeHistory = try FastingSessionHistory(workspaceID: workspace, sessions: [running])
        let fixedActive = try activeHistory.applying(correction(running, .activeStart(instant(500))), observed: instant(1_000))
        XCTAssertEqual(fixedActive.sessions[0].startedAt, instant(500)); XCTAssertEqual(fixedActive.sessions[0].state, .active)
    }
    func testCorrectionUsesAbsoluteInstantsAcrossDST() throws {
        let formatter = ISO8601DateFormatter()
        let before = try XCTUnwrap(Instant(date: XCTUnwrap(formatter.date(from: "2026-03-08T01:30:00-05:00"))))
        let after = try XCTUnwrap(Instant(date: XCTUnwrap(formatter.date(from: "2026-03-08T03:30:00-04:00"))))
        let initial = try FastingSession.start(id: RecordID(rawValue: UUID())!, workspaceID: workspace, at: before, observed: before)
            .ending(at: after, observed: after)
        let history = try FastingSessionHistory(workspaceID: workspace, sessions: [initial])
        let same = try history.applying(correction(initial, .completedInterval(start: before, end: after)), observed: after)
        XCTAssertEqual(try same.sessions[0].completedDurationMilliseconds(), 3_600_000)
        XCTAssertEqual(same, history)
    }
}
