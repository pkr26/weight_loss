import DomainTypes
import Foundation
import GuidanceDomain
import XCTest

final class IndependentTemporaryContextTests: XCTestCase {
    func testPrivateAndOffPurposeConstraintsDoNotChangeContentOrBoundaryTiming() throws {
        let workspace = try workspaceID()
        let planned = try item(workspace, 20, start: 1_000, end: 2_000, scopes: [.planning])
        let shared = try item(workspace, 21, start: 2_000, end: 4_000, scopes: [.planning, .reminders])
        let privateCurrent = try item(workspace, 1, start: 900, end: 1_250, scopes: [])
        let privateFuture = try item(workspace, 2, start: 1_300, end: 1_350, scopes: [])
        let coachCurrent = try item(workspace, 3, start: 1_010, end: 1_260, scopes: [.coach])
        let coachFuture = try item(workspace, 4, start: 1_240, end: 1_360, scopes: [.coach])
        let baseline = try TemporaryContext(workspaceID: workspace, constraints: [planned, shared])
        let augmented = try TemporaryContext(workspaceID: workspace,
                                            constraints: [coachFuture, privateFuture, planned, shared, privateCurrent, coachCurrent])
        for milliseconds: Int64 in [899, 900, 999, 1_000, 1_200, 1_240, 1_250, 1_300, 2_000, 4_000] {
            let observed = try stamp(milliseconds)
            let resolved = augmented.resolve(for: .planning, at: observed)
            XCTAssertEqual(resolved, baseline.resolve(for: .planning, at: observed))
            XCTAssertEqual(resolved.workspaceID, workspace)
            XCTAssertEqual(resolved.evaluatedAt, observed)
            XCTAssertEqual(resolved.purpose, .planning)
            let none = augmented.resolve(for: .foodSuggestions, at: observed)
            XCTAssertTrue(none.active.isEmpty)
            XCTAssertNil(none.nextTransitionAt)
        }
        let rightfulCoach = try augmented.resolve(for: .coach, at: stamp(1_200))
        XCTAssertEqual(rightfulCoach.active, [coachCurrent])
        XCTAssertEqual(rightfulCoach.nextTransitionAt, coachFuture.startsAt)
    }

    func testHalfOpenAdjacentIntervalsNeverReportAChangeAtTheEvaluationInstant() throws {
        let workspace = try workspaceID()
        let before = try item(workspace, 11, start: 100, end: 200, scopes: [.reminders])
        let after = try item(workspace, 12, start: 200, end: 201, scopes: [.reminders])
        let future = try item(workspace, 13, start: 300, end: 400, scopes: [.reminders])
        let context = try TemporaryContext(workspaceID: workspace, constraints: [after, future, before])
        let previous = try context.resolve(for: .reminders, at: stamp(199))
        XCTAssertEqual(previous.active, [before])
        XCTAssertEqual(previous.nextTransitionAt, before.endsAt)
        let joint = try context.resolve(for: .reminders, at: stamp(200))
        XCTAssertEqual(joint.active, [after])
        XCTAssertEqual(joint.nextTransitionAt, after.endsAt)
        let gap = try context.resolve(for: .reminders, at: stamp(201))
        XCTAssertTrue(gap.active.isEmpty)
        XCTAssertEqual(gap.nextTransitionAt, future.startsAt)
        let exactEnd = try context.resolve(for: .reminders, at: stamp(400))
        XCTAssertTrue(exactEnd.active.isEmpty)
        XCTAssertNil(exactEnd.nextTransitionAt)
    }

    func testTieOrderingAndSourceMetadataAreUnchangedUnderInputReordering() throws {
        let workspace = try workspaceID()
        let timezone = try XCTUnwrap(TimeZone(identifier: "Asia/Kathmandu"))
        let earlyLargerID = try item(workspace, 99, start: 900, end: 2_000, scopes: [.planning])
        let lowerID = try item(workspace, 2, start: 1_000, end: 3_000, scopes: [.planning],
                               source: .userAcceptedProposal, zone: timezone, confirmedAt: 444)
        let higherID = try item(workspace, 3, start: 1_000, end: 4_000, scopes: [.planning])
        let first = try TemporaryContext(workspaceID: workspace, constraints: [higherID, lowerID, earlyLargerID])
        let reversed = try TemporaryContext(workspaceID: workspace, constraints: [earlyLargerID, lowerID, higherID])
        let now = try stamp(1_000)
        let resolved = first.resolve(for: .planning, at: now)
        XCTAssertEqual(resolved, reversed.resolve(for: .planning, at: now))
        XCTAssertEqual(resolved.active, [earlyLargerID, lowerID, higherID])
        XCTAssertEqual(resolved.active[1].source, .userAcceptedProposal)
        XCTAssertEqual(resolved.active[1].eventTimeZoneID, timezone.identifier)
        XCTAssertEqual(resolved.active[1].lastConfirmedAt, try stamp(444))
        XCTAssertEqual(resolved.nextTransitionAt, earlyLargerID.endsAt)
    }

    func testRejectsDuplicateOrForeignEvenForOffPurposeConstraints() throws {
        let workspace = try workspaceID()
        let foreignWorkspace = try workspaceID()
        let first = try item(workspace, 9, start: 1_000, end: 2_000, scopes: [.planning])
        let duplicate = try item(workspace, 9, start: 3_000, end: 4_000, scopes: [])
        let foreign = try item(foreignWorkspace, 10, start: 1_000, end: 2_000, scopes: [.coach])
        XCTAssertNotEqual(first, duplicate)
        XCTAssertThrowsError(try TemporaryContext(workspaceID: workspace, constraints: [first, duplicate])) {
            XCTAssertEqual($0 as? TemporaryContextError, .duplicateConstraint)
        }
        XCTAssertThrowsError(try TemporaryContext(workspaceID: workspace, constraints: [first, foreign])) {
            XCTAssertEqual($0 as? TemporaryContextError, .foreignWorkspace)
        }
    }

    func testAdditionalAuthorizationsCannotChangeThePlanningProjection() throws {
        let workspace = try workspaceID()
        let retained = try item(workspace, 33, start: 1_000, end: 1_500, scopes: [.planning])
        let retainedWithCoach = try item(workspace, 33, start: 1_000, end: 1_500, scopes: [.planning, .coach])
        let future = try item(workspace, 34, start: 1_500, end: 2_000, scopes: [.planning])
        let futureWithCoach = try item(workspace, 34, start: 1_500, end: 2_000, scopes: [.planning, .coach])
        let first = try TemporaryContext(workspaceID: workspace, constraints: [retained, future])
        let second = try TemporaryContext(workspaceID: workspace, constraints: [futureWithCoach, retainedWithCoach])
        for time: Int64 in [999, 1_000, 1_200, 1_499, 1_500, 1_999, 2_000] {
            let now = try stamp(time)
            XCTAssertEqual(first.resolve(for: .planning, at: now), second.resolve(for: .planning, at: now))
        }
        let now = try stamp(1_200)
        let noCoach = first.resolve(for: .coach, at: now)
        XCTAssertTrue(noCoach.active.isEmpty)
        XCTAssertNil(noCoach.nextTransitionAt)
        let allowedCoach = second.resolve(for: .coach, at: now)
        let scoped = try item(workspace, 33, start: 1_000, end: 1_500, scopes: [.coach])
        XCTAssertEqual(allowedCoach.active, [scoped])
        XCTAssertEqual(allowedCoach.nextTransitionAt, scoped.endsAt)
    }

    private func item(_ workspace: WorkspaceID, _ seed: Int, start: Int64, end: Int64, scopes: Set<ContextPurpose>,
                      source: ContextPreferenceSource = .userDeclared, zone: TimeZone = .gmt,
                      confirmedAt: Int64 = 0) throws -> TemporaryContextConstraint {
        let text = String(format: "00000000-0000-4000-8000-%012llx", Int64(seed))
        let id = try XCTUnwrap(RecordID(rawValue: XCTUnwrap(UUID(uuidString: text))))
        return try XCTUnwrap(TemporaryContextConstraint(id: id, workspaceID: workspace,
                                                        kind: .scheduleConstraint, startsAt: stamp(start), endsAt: stamp(end),
                                                        eventTimeZone: zone, source: source,
                                                        lastConfirmedAt: stamp(confirmedAt), purposeScopes: scopes))
    }

    private func workspaceID() throws -> WorkspaceID { try XCTUnwrap(WorkspaceID(rawValue: UUID())) }
    private func stamp(_ value: Int64) throws -> Instant { try XCTUnwrap(Instant(millisecondsSince1970: value)) }
}
