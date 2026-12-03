import DomainTypes
import Foundation
import GuidanceDomain
import XCTest

final class TemporaryContextTests: XCTestCase {
    func testStartIsInclusiveAndEndIsExclusive() throws {
        let workspace = try workspaceID()
        let first = try constraint(workspace, start: 1_000, end: 2_000, scopes: [.planning])
        let second = try constraint(workspace, start: 2_000, end: 3_000, scopes: [.planning])
        let context = try TemporaryContext(workspaceID: workspace, constraints: [second, first])
        let before = try context.resolve(for: .planning, at: instant(999))
        let start = try context.resolve(for: .planning, at: instant(1_000))
        let transition = try context.resolve(for: .planning, at: instant(2_000))
        let after = try context.resolve(for: .planning, at: instant(3_000))

        XCTAssertTrue(before.active.isEmpty)
        XCTAssertEqual(before.nextTransitionAt, first.startsAt)
        XCTAssertEqual(start.active, [first])
        XCTAssertEqual(start.nextTransitionAt, first.endsAt)
        XCTAssertEqual(transition.active, [second])
        XCTAssertEqual(transition.nextTransitionAt, second.endsAt)
        XCTAssertTrue(after.active.isEmpty)
        XCTAssertNil(after.nextTransitionAt)
    }

    func testOtherPurposesCannotSupplyContentOrTransitionTiming() throws {
        let workspace = try workspaceID()
        let planning = try constraint(workspace, start: 1_000, end: 2_000, scopes: [.planning])
        let coach = try constraint(workspace, start: 1_100, end: 1_200, scopes: [.coach])
        let context = try TemporaryContext(workspaceID: workspace, constraints: [coach, planning])
        let resolved = try context.resolve(for: .planning, at: instant(1_050))
        XCTAssertEqual(resolved.active, [planning])
        XCTAssertEqual(resolved.nextTransitionAt, planning.endsAt)
        XCTAssertEqual(resolved.workspaceID, workspace)
        let reminders = try context.resolve(for: .reminders, at: instant(1_050))
        XCTAssertTrue(reminders.active.isEmpty)
        XCTAssertNil(reminders.nextTransitionAt)
    }

    func testOrderIsStableAndEarliestScopedChangeCanBeAStart() throws {
        let workspace = try workspaceID()
        let first = try constraint(workspace, start: 1_000, end: 4_000, scopes: [.planning])
        let second = try constraint(workspace, start: 1_000, end: 3_000, scopes: [.planning])
        let next = try constraint(workspace, start: 2_000, end: 5_000, scopes: [.planning])
        let ordered = try TemporaryContext(workspaceID: workspace, constraints: [first, second, next])
        let reversed = try TemporaryContext(workspaceID: workspace, constraints: [next, second, first])
        let now = try instant(1_500)
        let result = ordered.resolve(for: .planning, at: now)
        XCTAssertEqual(result, reversed.resolve(for: .planning, at: now))
        XCTAssertEqual(result.nextTransitionAt, next.startsAt)
    }

    func testOtherScopesDoNotChangeTheRequestedPurposeProjection() throws {
        let workspace = try workspaceID()
        let planning = try constraint(workspace, start: 1_000, end: 2_000, scopes: [.planning])
        let zone = try XCTUnwrap(TimeZone(identifier: planning.eventTimeZoneID))
        let expanded = try XCTUnwrap(TemporaryContextConstraint(id: planning.id, workspaceID: workspace, kind: planning.kind,
                                                                 startsAt: planning.startsAt, endsAt: planning.endsAt,
                                                                 eventTimeZone: zone, source: planning.source,
                                                                 lastConfirmedAt: planning.lastConfirmedAt, purposeScopes: [.planning, .coach]))
        let base = try TemporaryContext(workspaceID: workspace, constraints: [planning])
        let alsoCoach = try TemporaryContext(workspaceID: workspace, constraints: [expanded])
        let observation = try instant(1_200)

        XCTAssertEqual(base.resolve(for: .planning, at: observation), alsoCoach.resolve(for: .planning, at: observation))
        XCTAssertTrue(base.resolve(for: .coach, at: observation).active.isEmpty)
        XCTAssertEqual(alsoCoach.resolve(for: .coach, at: observation).active.map(\.id), [planning.id])
    }

    func testInvalidIntervalsDuplicatesAndForeignWorkspacesAreRefused() throws {
        let workspace = try workspaceID()
        let valid = try constraint(workspace, start: 1_000, end: 2_000, scopes: [.planning])
        let zone = try XCTUnwrap(TimeZone(identifier: valid.eventTimeZoneID))
        for invalidStart in [2_000, 2_001] as [Int64] {
            XCTAssertNil(TemporaryContextConstraint(id: valid.id, workspaceID: workspace, kind: valid.kind,
                                                    startsAt: try instant(invalidStart), endsAt: valid.endsAt, eventTimeZone: zone,
                                                    source: valid.source, lastConfirmedAt: valid.lastConfirmedAt, purposeScopes: [.planning]))
        }
        XCTAssertThrowsError(try TemporaryContext(workspaceID: workspace, constraints: [valid, valid])) {
            XCTAssertEqual($0 as? TemporaryContextError, .duplicateConstraint)
        }
        XCTAssertThrowsError(try TemporaryContext(workspaceID: workspaceID(), constraints: [valid])) {
            XCTAssertEqual($0 as? TemporaryContextError, .foreignWorkspace)
        }
    }

    private func constraint(_ workspace: WorkspaceID, start: Int64, end: Int64,
                            scopes: Set<ContextPurpose>) throws -> TemporaryContextConstraint {
        let id = try XCTUnwrap(RecordID(rawValue: UUID()))
        let zone = try XCTUnwrap(TimeZone(identifier: "America/Phoenix"))
        return try XCTUnwrap(TemporaryContextConstraint(id: id, workspaceID: workspace, kind: .travel,
                                                       startsAt: instant(start), endsAt: instant(end), eventTimeZone: zone,
                                                       source: .userDeclared, lastConfirmedAt: instant(0), purposeScopes: scopes))
    }

    private func workspaceID() throws -> WorkspaceID { try XCTUnwrap(WorkspaceID(rawValue: UUID())) }
    private func instant(_ milliseconds: Int64) throws -> Instant { try XCTUnwrap(Instant(millisecondsSince1970: milliseconds)) }
}
