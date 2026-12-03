import DomainTypes
import Foundation
import MotivationDomain
import XCTest

final class IndependentAwardCollectionTests: XCTestCase {
    func testTogglingOneAwardPreservesEveryFactAndUntouchedVisibility() throws {
        let workspace = try newWorkspace()
        let zone = try XCTUnwrap(TimeZone(identifier: "Asia/Kathmandu"))
        let first = EarnedAward(fact: try fact(workspace, "first"), hiddenAt: try instant(5_000))
        let chosen = try fact(workspace, "chosen", zone: zone)
        let support = try Set([newRecord(), newRecord()])
        let second = EarnedAward(fact: chosen, supportingEventIDs: support, retainedAfterCorrection: true)
        let third = EarnedAward(fact: try fact(workspace, "third"))
        let initial = try AwardCollection(workspaceID: workspace, awards: [first, second, third])

        let hiddenAt = try instant(10_001)
        let hidden = try initial.settingHidden(chosen.id, at: hiddenAt)
        XCTAssertEqual(hidden.awards.map(\.fact), initial.awards.map(\.fact))
        XCTAssertEqual(hidden.awards[1].fact.ruleTimeZoneID, zone.identifier)
        XCTAssertEqual(hidden.awards[1].supportingEventIDs, support)
        XCTAssertEqual(hidden.awards[1].hiddenAt, hiddenAt)
        XCTAssertTrue(hidden.awards[1].retainedAfterCorrection)
        XCTAssertEqual(hidden.awards[0], first)
        XCTAssertEqual(hidden.awards[2], third)
        XCTAssertEqual(hidden.visibleAwards, [third])
        let repeated = try hidden.settingHidden(chosen.id, at: hiddenAt)
        XCTAssertEqual(repeated, hidden)
        let shown = try repeated.settingHidden(chosen.id, at: nil)
        XCTAssertEqual(shown, initial)
        XCTAssertEqual(shown.visibleAwards, [second, third])
        XCTAssertEqual(initial.awards, [first, second, third])
    }

    func testStaleSupportInputsAreDiscardedAndRemainAbsentThroughHideShowCycles() throws {
        let workspace = try newWorkspace()
        let keptFact = try fact(workspace, "archived")
        let saved = [try newRecord(), try newRecord()]
        let removed = EarnedAward(fact: keptFact, supportingEventIDs: Set(saved), supportingDetailsRemoved: true)
        let other = EarnedAward(fact: try fact(workspace, "unaffected"), supportingEventIDs: [saved[1]])
        var collection = try AwardCollection(workspaceID: workspace, awards: [removed, other])
        for when in [try instant(8_000), nil, try instant(9_000), nil] {
            collection = try collection.settingHidden(keptFact.id, at: when)
            let current = collection.awards[0]
            XCTAssertEqual(current.fact, keptFact)
            XCTAssertEqual(current.supportingEventIDs, [])
            XCTAssertTrue(current.supportingDetailsRemoved)
            XCTAssertFalse(current.retainedAfterCorrection)
            XCTAssertTrue(current.isRetainedHistory)
            XCTAssertEqual(collection.awards[1], other)
            if when == nil {
                XCTAssertEqual(collection.visibleAwards.map(\.supportingEventIDs), [[], [saved[1]]])
            } else {
                XCTAssertEqual(collection.visibleAwards, [other])
            }
        }
    }

    func testMilestoneIdentityUsesTheFullDefinitionVersionAndMilestoneTuple() throws {
        let workspace = try newWorkspace()
        let first = EarnedAward(fact: try fact(workspace, "learn", version: "2026-01", milestone: "one"))
        let otherDefinition = EarnedAward(fact: try fact(workspace, "return", version: "2026-01", milestone: "one"))
        let otherMilestone = EarnedAward(fact: try fact(workspace, "learn", version: "2026-01", milestone: "two"))
        let otherVersion = EarnedAward(fact: try fact(workspace, "learn", version: "2026-02", milestone: "one"))
        let allowed = [first, otherDefinition, otherMilestone, otherVersion]
        XCTAssertEqual(try AwardCollection(workspaceID: workspace, awards: allowed).visibleAwards, allowed)

        let semanticDuplicate = EarnedAward(fact: try fact(workspace, "learn", version: "2026-01", milestone: "one"))
        XCTAssertNotEqual(semanticDuplicate.fact.id, first.fact.id)
        XCTAssertThrowsError(try AwardCollection(workspaceID: workspace, awards: allowed + [semanticDuplicate])) {
            XCTAssertEqual($0 as? AwardCollectionError, .duplicateMilestone)
        }
    }

    func testForeignAndDuplicateIDsAreRejectedEvenWhenRulesDiffer() throws {
        let home = try newWorkspace()
        let foreign = try newWorkspace()
        let shared = try newRecord()
        let first = EarnedAward(fact: try fact(home, "one", record: shared))
        let altered = EarnedAward(fact: try fact(home, "two", record: shared), retainedAfterCorrection: true)
        let unrelated = EarnedAward(fact: try fact(foreign, "three"))
        XCTAssertThrowsError(try AwardCollection(workspaceID: home, awards: [first, altered])) {
            XCTAssertEqual($0 as? AwardCollectionError, .duplicateAward)
        }
        XCTAssertThrowsError(try AwardCollection(workspaceID: home, awards: [first, unrelated])) {
            XCTAssertEqual($0 as? AwardCollectionError, .foreignWorkspace)
        }
        let retained = try AwardCollection(workspaceID: home, awards: [first])
        XCTAssertThrowsError(try retained.settingHidden(unrelated.fact.id, at: instant(9_000))) {
            XCTAssertEqual($0 as? AwardCollectionError, .missingAward)
        }
        XCTAssertEqual(retained.visibleAwards, [first])
    }

    private func fact(_ workspace: WorkspaceID, _ name: String, version: String = "v1", milestone: String = "one",
                      zone: TimeZone = .gmt, record: RecordID? = nil) throws -> EarnedAwardFact {
        let key = try XCTUnwrap(AwardRuleKey(definitionID: name, definitionVersion: version, milestoneKey: milestone))
        return try EarnedAwardFact(id: record ?? newRecord(), workspaceID: workspace, rule: key,
                                   earnedAt: instant(1_000), ruleTimeZone: zone)
    }

    private func newWorkspace() throws -> WorkspaceID { try XCTUnwrap(WorkspaceID(rawValue: UUID())) }
    private func newRecord() throws -> RecordID { try XCTUnwrap(RecordID(rawValue: UUID())) }
    private func instant(_ value: Int64) throws -> Instant { try XCTUnwrap(Instant(millisecondsSince1970: value)) }
}
