import DomainTypes
import FastingDomain
import Foundation
import XCTest

final class FastingSessionHistoryTests: XCTestCase {
    private let workspace = WorkspaceID(rawValue: UUID(uuidString: "23456789-abcd-4efa-8bcd-23456789abcd")!)!
    private func id() -> RecordID { RecordID(rawValue: UUID())! }
    private func instant(_ value: Int64) -> Instant { Instant(millisecondsSince1970: value)! }
    private func active(_ start: Int64, id: RecordID? = nil, workspace: WorkspaceID? = nil) throws -> FastingSession {
        try FastingSession.start(id: id ?? self.id(), workspaceID: workspace ?? self.workspace,
                                 at: instant(start), observed: instant(start))
    }
    private func completed(_ start: Int64, _ end: Int64, id: RecordID? = nil, workspace: WorkspaceID? = nil) throws -> FastingSession {
        try active(start, id: id, workspace: workspace).ending(at: instant(end), observed: instant(end))
    }
    func testAdjacentSessionsAndUnsortedInputPreserveOrder() throws {
        let first = try completed(0, 1_000)
        let second = try completed(1_000, 2_000)
        let current = try active(2_000)
        let original = [current, first, second]
        let history = try FastingSessionHistory(workspaceID: workspace, sessions: original)
        XCTAssertEqual(history.workspaceID, workspace)
        XCTAssertEqual(history.sessions, original)
        XCTAssertEqual(history.sessions.map(\.startedAt), [instant(2_000), instant(0), instant(1_000)])
    }

    func testReadByStableIDReturnsOnlyAnExistingSession() throws {
        let recorded = try completed(0, 1_000)
        let current = try active(1_000)
        let history = try FastingSessionHistory(workspaceID: workspace, sessions: [current, recorded])

        XCTAssertEqual(history.session(id: recorded.id), recorded)
        XCTAssertEqual(history.session(id: current.id), current)
        XCTAssertNil(history.session(id: id()))
    }

    func testRawHistoryQueryUsesHalfOpenIntervalsAndPreservesOrder() throws {
        let first = try completed(0, 1_000)
        let second = try completed(1_000, 2_000)
        let current = try active(2_000)
        let history = try FastingSessionHistory(workspaceID: workspace, sessions: [current, first, second])

        XCTAssertEqual(history.overlapping(instant(1_000)..<instant(2_000)).sessions, [second])
        XCTAssertEqual(history.overlapping(instant(3_000)..<instant(4_000)).sessions, [current])

        let overlapping = history.overlapping(instant(500)..<instant(2_500))
        XCTAssertEqual(overlapping.workspaceID, workspace)
        XCTAssertEqual(overlapping.sessions, [current, first, second])
        let empty = history.overlapping(instant(1_500)..<instant(1_500))
        XCTAssertEqual(empty.workspaceID, workspace)
        XCTAssertTrue(empty.sessions.isEmpty)
    }

    func testNestedEqualAndPartialIntervalsRejectInBothOrders() throws {
        let intervals: [(Int64, Int64, Int64, Int64)] = [
            (0, 10, 2, 4), (0, 10, 0, 10), (0, 10, 9, 20), (0, 10, 0, 1), (0, 10, -1, 1)
        ]
        for (a, b, c, d) in intervals {
            let first = try completed(a, b); let second = try completed(c, d)
            for sessions in [[first, second], [second, first]] {
                XCTAssertThrowsError(try FastingSessionHistory(workspaceID: workspace, sessions: sessions)) {
                    XCTAssertEqual($0 as? FastingSessionHistoryError, .overlappingIntervals)
                }
            }
        }
    }
    func testActiveIsOpenEndedAndMaximumInstantIsNotInfinitySentinel() throws {
        let active = try active(10)
        let before = try completed(0, 10)
        XCTAssertNoThrow(try FastingSessionHistory(workspaceID: workspace, sessions: [active, before]))
        for other in [try completed(0, 11), try completed(10, 11), try completed(11, 12)] {
            XCTAssertThrowsError(try FastingSessionHistory(workspaceID: workspace, sessions: [other, active])) {
                XCTAssertEqual($0 as? FastingSessionHistoryError, .overlappingIntervals)
            }
        }
        let maximum = Instant.maximumMillisecondsSince1970
        let atMaximum = try self.active(maximum)
        let finishesAtMaximum = try completed(maximum - 1, maximum)
        XCTAssertNoThrow(try FastingSessionHistory(workspaceID: workspace, sessions: [atMaximum, finishesAtMaximum]))
        let startsBeforeMaximum = try self.active(maximum - 1)
        XCTAssertThrowsError(try FastingSessionHistory(workspaceID: workspace, sessions: [startsBeforeMaximum, finishesAtMaximum])) {
            XCTAssertEqual($0 as? FastingSessionHistoryError, .overlappingIntervals)
        }
    }
    func testIdentityWorkspaceAndMultipleActiveErrorsPreservePriorHistory() throws {
        let first = try completed(0, 10)
        let initial = try FastingSessionHistory(workspaceID: workspace, sessions: [first])
        let before = initial
        XCTAssertThrowsError(try initial.adding(first)) { XCTAssertEqual($0 as? FastingSessionHistoryError, .duplicateID) }
        let foreign = WorkspaceID(rawValue: UUID())!
        XCTAssertThrowsError(try initial.adding(completed(10, 20, workspace: foreign))) {
            XCTAssertEqual($0 as? FastingSessionHistoryError, .foreignWorkspace)
        }
        XCTAssertThrowsError(try FastingSessionHistory(workspaceID: workspace, sessions: [first, first])) {
            XCTAssertEqual($0 as? FastingSessionHistoryError, .duplicateID)
        }
        let oneActive = try initial.adding(active(10))
        let snapshot = oneActive
        XCTAssertThrowsError(try oneActive.adding(active(20))) { XCTAssertEqual($0 as? FastingSessionHistoryError, .multipleActive) }
        XCTAssertEqual(oneActive, snapshot)
        XCTAssertEqual(initial, before)
    }
    func testReplaceIsExplicitAndRejectsMissingForeignOrOverlappingValues() throws {
        let first = try completed(0, 10)
        let second = try completed(20, 30)
        let initial = try FastingSessionHistory(workspaceID: workspace, sessions: [first, second])
        let explicitReplacement = try completed(10, 20, id: second.id)
        let replaced = try initial.replacing(explicitReplacement)
        XCTAssertEqual(replaced.sessions, [first, explicitReplacement])
        XCTAssertEqual(replaced.sessions[1].startedAt, instant(10))
        XCTAssertEqual(initial.sessions, [first, second])
        XCTAssertThrowsError(try initial.replacing(completed(30, 40))) {
            XCTAssertEqual($0 as? FastingSessionHistoryError, .missingSession)
        }
        let foreign = WorkspaceID(rawValue: UUID())!
        XCTAssertThrowsError(try initial.replacing(completed(20, 30, id: second.id, workspace: foreign))) {
            XCTAssertEqual($0 as? FastingSessionHistoryError, .foreignWorkspace)
        }
        XCTAssertThrowsError(try initial.replacing(completed(9, 25, id: second.id))) {
            XCTAssertEqual($0 as? FastingSessionHistoryError, .overlappingIntervals)
        }
        XCTAssertEqual(initial.sessions, [first, second])
    }
    func testEndingAnActiveSessionRequiresExplicitReplacement() throws {
        let active = try self.active(1_000)
        let history = try FastingSessionHistory(workspaceID: workspace, sessions: [active])
        let ended = try active.ending(at: instant(1_500), observed: instant(1_500))
        let updated = try history.replacing(ended)
        XCTAssertEqual(history.sessions, [active])
        XCTAssertEqual(updated.sessions, [ended])
        XCTAssertEqual(try ended.completedDurationMilliseconds(), 500)
    }
}
