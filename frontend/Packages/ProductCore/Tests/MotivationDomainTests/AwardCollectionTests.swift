import DomainTypes
import Foundation
import MotivationDomain
import XCTest

final class AwardCollectionTests: XCTestCase {
    func testHideAndUnhideChangeOnlyCollectionVisibility() throws {
        let workspace = try workspaceID()
        let fact = try fact(workspace)
        let support = try recordID()
        let award = EarnedAward(fact: fact, supportingEventIDs: [support], retainedAfterCorrection: true)
        let collection = try AwardCollection(workspaceID: workspace, awards: [award])
        let hidden = try collection.settingHidden(fact.id, at: instant(2_000))
        let stored = try XCTUnwrap(hidden.awards.first)

        XCTAssertTrue(hidden.visibleAwards.isEmpty)
        XCTAssertEqual(collection.visibleAwards, [award])
        XCTAssertEqual(stored.fact, fact)
        XCTAssertEqual(stored.supportingEventIDs, [support])
        XCTAssertTrue(stored.isRetainedHistory)
        XCTAssertEqual(try hidden.settingHidden(fact.id, at: nil), collection)
    }

    func testRemovedSupportingDetailsCannotReturnThroughVisibilityChanges() throws {
        let workspace = try workspaceID()
        let fact = try fact(workspace)
        let retained = EarnedAward(fact: fact, supportingEventIDs: [try recordID()], supportingDetailsRemoved: true)
        let collection = try AwardCollection(workspaceID: workspace, awards: [retained])
        let hidden = try collection.settingHidden(fact.id, at: instant(2_000))
        let visible = try hidden.settingHidden(fact.id, at: nil)
        XCTAssertTrue(visible.visibleAwards.first?.supportingEventIDs.isEmpty == true)
        XCTAssertTrue(visible.visibleAwards.first?.isRetainedHistory == true)
        XCTAssertEqual(visible.visibleAwards.first?.fact, fact)
    }

    func testDuplicateAwardAndMilestoneAreDifferentErrors() throws {
        let workspace = try workspaceID()
        let first = try EarnedAward(fact: fact(workspace))
        let duplicate = try EarnedAward(fact: fact(workspace))
        XCTAssertThrowsError(try AwardCollection(workspaceID: workspace, awards: [first, first])) {
            XCTAssertEqual($0 as? AwardCollectionError, .duplicateAward)
        }
        XCTAssertThrowsError(try AwardCollection(workspaceID: workspace, awards: [first, duplicate])) {
            XCTAssertEqual($0 as? AwardCollectionError, .duplicateMilestone)
        }
        let laterVersion = try EarnedAward(fact: fact(workspace, version: "two"))
        XCTAssertEqual(try AwardCollection(workspaceID: workspace, awards: [first, laterVersion]).visibleAwards,
                       [first, laterVersion])
    }

    func testForeignWorkspaceAndUnknownVisibilityUpdateFailClosed() throws {
        let workspace = try workspaceID()
        let award = try EarnedAward(fact: fact(workspace))
        XCTAssertThrowsError(try AwardCollection(workspaceID: workspaceID(), awards: [award])) {
            XCTAssertEqual($0 as? AwardCollectionError, .foreignWorkspace)
        }
        let collection = try AwardCollection(workspaceID: workspace, awards: [award])
        XCTAssertThrowsError(try collection.settingHidden(recordID(), at: nil)) {
            XCTAssertEqual($0 as? AwardCollectionError, .missingAward)
        }
        XCTAssertNil(AwardRuleKey(definitionID: "study", definitionVersion: "one", milestoneKey: " "))
    }

    private func fact(_ workspace: WorkspaceID, version: String = "one") throws -> EarnedAwardFact {
        let rule = try XCTUnwrap(AwardRuleKey(definitionID: "study", definitionVersion: version, milestoneKey: "return"))
        return try EarnedAwardFact(id: recordID(), workspaceID: workspace, rule: rule,
                                   earnedAt: instant(1_000), ruleTimeZone: XCTUnwrap(TimeZone(secondsFromGMT: 0)))
    }

    private func workspaceID() throws -> WorkspaceID { try XCTUnwrap(WorkspaceID(rawValue: UUID())) }
    private func recordID() throws -> RecordID { try XCTUnwrap(RecordID(rawValue: UUID())) }
    private func instant(_ milliseconds: Int64) throws -> Instant { try XCTUnwrap(Instant(millisecondsSince1970: milliseconds)) }
}
