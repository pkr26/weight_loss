import DomainTypes
import FastingDomain
import Foundation
import XCTest

final class IndependentSessionHistoryTests: XCTestCase {
    private func uuid(_ n: Int) -> UUID { UUID(uuidString: String(format: "00000000-0000-4000-8000-%012llx", UInt64(n)))! }
    private func wid(_ n: Int = 1) -> WorkspaceID { WorkspaceID(rawValue: uuid(n))! }
    private func rid(_ n: Int) -> RecordID { RecordID(rawValue: uuid(n))! }
    private func instant(_ value: Int64) -> Instant { Instant(millisecondsSince1970: value)! }
    private func session(_ id: Int, _ start: Int64, _ end: Int64? = nil, workspace: Int = 1) throws -> FastingSession {
        let value = try FastingSession.start(id: rid(id), workspaceID: wid(workspace), at: instant(start), observed: instant(start))
        guard let end else { return value }
        return try value.ending(at: instant(end), observed: instant(end))
    }
    private func history(_ sessions: [FastingSession]) throws -> FastingSessionHistory {
        try FastingSessionHistory(workspaceID: wid(), sessions: sessions)
    }

    func testCallerOrderAndHalfOpenAdjacencyInEitherInputOrder() throws {
        let a = try session(10, 0, 10), b = try session(11, 10, 20), c = try session(12, 20, 30)
        let reverse = try history([c, b, a])
        XCTAssertEqual(reverse.workspaceID, wid()); XCTAssertEqual(reverse.sessions, [c, b, a])
        XCTAssertEqual(try history([a, b]).sessions, [a, b]); XCTAssertEqual(try history([b, a]).sessions, [b, a])
        let empty = try history([]); XCTAssertEqual(empty.sessions, [])
        let extended = try empty.adding(b).adding(a).adding(c)
        XCTAssertEqual(extended.sessions, [b, a, c]); XCTAssertEqual(empty.sessions, [])
    }

    func testNestedEqualStartEqualEndAndOneMillisecondOverlapAreRejected() throws {
        let outer = try session(10, 0, 100)
        for other in [try session(11, 1, 99), try session(12, 0, 100), try session(13, 0, 1),
                      try session(14, 99, 100), try session(15, 99, 101), try session(16, -1, 1)] {
            for pair in [[outer, other], [other, outer]] {
                XCTAssertThrowsError(try history(pair)) { XCTAssertEqual($0 as? FastingSessionHistoryError, .overlappingIntervals) }
            }
        }
        XCTAssertNoThrow(try history([outer, session(17, 100, 101)]))
        XCTAssertNoThrow(try history([session(18, -1, 0), outer]))
    }

    func testUnsortedNestedHistoryCannotHideOverlaps() throws {
        let outer = try session(110, 0, 100), nested = try session(111, 10, 20), later = try session(112, 30, 40)
        for ordered in [[later, nested, outer], [nested, outer, later], [outer, later, nested]] {
            XCTAssertThrowsError(try history(ordered)) { XCTAssertEqual($0 as? FastingSessionHistoryError, .overlappingIntervals) }
        }
    }

    func testActiveIsOpenEndedAndOneActiveIsEnforced() throws {
        let active = try session(20, 10), before = try session(21, 0, 10)
        XCTAssertNoThrow(try history([active, before])); XCTAssertNoThrow(try history([before, active]))
        for overlap in [try session(22, 9, 11), try session(23, 10, 11), try session(24, 11, 12)] {
            XCTAssertThrowsError(try history([active, overlap])) { XCTAssertEqual($0 as? FastingSessionHistoryError, .overlappingIntervals) }
            XCTAssertThrowsError(try history([overlap, active])) { XCTAssertEqual($0 as? FastingSessionHistoryError, .overlappingIntervals) }
        }
        XCTAssertThrowsError(try history([active, session(25, -1)])) { XCTAssertEqual($0 as? FastingSessionHistoryError, .multipleActive) }
    }

    func testReachedTargetDoesNotSilentlyCloseAnActiveSession() throws {
        let active = try FastingSession.start(id: rid(26), workspaceID: wid(), at: instant(10), observed: instant(10), targetSeconds: 0)
        XCTAssertEqual(try active.timer(observed: instant(10)).targetProgress, .reached)
        let original = try history([active])
        XCTAssertThrowsError(try original.adding(session(27, 11))) { XCTAssertEqual($0 as? FastingSessionHistoryError, .multipleActive) }
        XCTAssertEqual(original.sessions, [active]); XCTAssertEqual(original.sessions[0].state, .active)
    }

    func testMaximumInstantIsNotFiniteInfinitySentinel() throws {
        let min = Instant.minimumMillisecondsSince1970, max = Instant.maximumMillisecondsSince1970
        let earlier = try session(30, min, max - 1), lastMillisecond = try session(31, max - 1, max), active = try session(32, max)
        let value = try history([active, earlier, lastMillisecond])
        XCTAssertEqual(value.sessions, [active, earlier, lastMillisecond])
        XCTAssertEqual(value.sessions[0].startedAt, instant(max))
        XCTAssertEqual(value.sessions[0].state, .active)
        XCTAssertThrowsError(try history([session(33, min), active])) { XCTAssertEqual($0 as? FastingSessionHistoryError, .multipleActive) }
    }

    func testDuplicateForeignMissingAndOverlappingEditsPreservePriorValue() throws {
        let a = try session(40, 0, 10), b = try session(41, 10, 20), active = try session(42, 20)
        let original = try history([b, a, active]), before = original.sessions
        XCTAssertThrowsError(try original.adding(session(40, -20, -10))) { XCTAssertEqual($0 as? FastingSessionHistoryError, .duplicateID) }
        XCTAssertThrowsError(try original.adding(session(43, -20, -10, workspace: 9))) { XCTAssertEqual($0 as? FastingSessionHistoryError, .foreignWorkspace) }
        XCTAssertThrowsError(try original.adding(session(44, 9, 11))) { XCTAssertEqual($0 as? FastingSessionHistoryError, .overlappingIntervals) }
        XCTAssertThrowsError(try original.adding(session(45, 200))) { XCTAssertEqual($0 as? FastingSessionHistoryError, .multipleActive) }
        XCTAssertThrowsError(try original.replacing(session(99, -20, -10))) { XCTAssertEqual($0 as? FastingSessionHistoryError, .missingSession) }
        XCTAssertThrowsError(try original.replacing(session(40, -20, -10, workspace: 9))) { XCTAssertEqual($0 as? FastingSessionHistoryError, .foreignWorkspace) }
        XCTAssertThrowsError(try original.replacing(session(40, 9, 11))) { XCTAssertEqual($0 as? FastingSessionHistoryError, .overlappingIntervals) }
        XCTAssertEqual(original.sessions, before); XCTAssertEqual(original.workspaceID, wid())
        XCTAssertEqual(a.startedAt, instant(0)); XCTAssertEqual(active.state, .active)
    }

    func testReplacementUsesExactSuppliedSessionAndKeepsPosition() throws {
        let a = try session(50, 0, 10), b = try session(51, 10, 20), active = try session(52, 20)
        let original = try history([b, a, active])
        let replacement = try session(50, -3, 8)
        let changed = try original.replacing(replacement)
        XCTAssertEqual(changed.sessions, [b, replacement, active]); XCTAssertEqual(original.sessions, [b, a, active])
        XCTAssertEqual(changed.sessions[1].id, a.id); XCTAssertEqual(changed.sessions[1].startedAt, instant(-3))
        let ended = try active.ending(at: instant(21), observed: instant(21))
        let closed = try changed.replacing(ended)
        XCTAssertEqual(closed.sessions, [b, replacement, ended]); XCTAssertEqual(changed.sessions, [b, replacement, active])
        XCTAssertEqual(try closed.sessions[2].completedDurationMilliseconds(), 1)
    }

    func testExhaustiveSmallIntervalsAgainstDiscreteTickOracle() throws {
        struct Interval { let start: Int64; let end: Int64? }
        var intervals: [Interval] = []
        for begin in Int64(-3)...Int64(3) {
            for end in (begin + 1)...Int64(4) { intervals.append(Interval(start: begin, end: end)) }
            intervals.append(Interval(start: begin, end: nil))
        }
        var tested = 0
        for a in intervals {
            for b in intervals {
                let left = try session(70, a.start, a.end), right = try session(71, b.start, b.end)
                let overlaps = (Int64(-3)...Int64(4)).contains { tick in
                    let inA = tick >= a.start && (a.end.map { tick < $0 } ?? true)
                    let inB = tick >= b.start && (b.end.map { tick < $0 } ?? true)
                    return inA && inB
                }
                do {
                    let result = try history([left, right])
                    XCTAssertFalse(overlaps, "accepted overlapping \(a) and \(b)")
                    XCTAssertEqual(result.sessions, [left, right])
                } catch {
                    XCTAssertTrue(overlaps, "rejected adjacent/disjoint \(a) and \(b): \(error)")
                    XCTAssertTrue((error as? FastingSessionHistoryError) == .overlappingIntervals || (error as? FastingSessionHistoryError) == .multipleActive)
                }
                tested += 1
            }
        }
        XCTAssertEqual(tested, intervals.count * intervals.count)
        XCTAssertGreaterThan(tested, 1_000)
    }
}
