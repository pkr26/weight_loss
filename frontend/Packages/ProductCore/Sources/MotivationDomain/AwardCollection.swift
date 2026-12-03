import DomainTypes
import Foundation

public struct AwardRuleKey: Hashable, Sendable {
    public let definitionID: String
    public let definitionVersion: String
    public let milestoneKey: String

    public init?(definitionID: String, definitionVersion: String, milestoneKey: String) {
        guard [definitionID, definitionVersion, milestoneKey].allSatisfy({
            !$0.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
        }) else { return nil }
        self.definitionID = definitionID
        self.definitionVersion = definitionVersion
        self.milestoneKey = milestoneKey
    }
}

public struct EarnedAwardFact: Equatable, Sendable {
    public let id: RecordID
    public let workspaceID: WorkspaceID
    public let rule: AwardRuleKey
    public let earnedAt: Instant
    public let ruleTimeZoneID: String

    public init(id: RecordID, workspaceID: WorkspaceID, rule: AwardRuleKey, earnedAt: Instant, ruleTimeZone: TimeZone) {
        self.id = id
        self.workspaceID = workspaceID
        self.rule = rule
        self.earnedAt = earnedAt
        self.ruleTimeZoneID = ruleTimeZone.identifier
    }
}

public struct EarnedAward: Equatable, Sendable {
    public let fact: EarnedAwardFact
    public let supportingEventIDs: Set<RecordID>
    public let retainedAfterCorrection: Bool
    public let supportingDetailsRemoved: Bool
    public let hiddenAt: Instant?

    public var isRetainedHistory: Bool { retainedAfterCorrection || supportingDetailsRemoved }

    public init(fact: EarnedAwardFact, supportingEventIDs: Set<RecordID> = [],
                retainedAfterCorrection: Bool = false, supportingDetailsRemoved: Bool = false,
                hiddenAt: Instant? = nil) {
        self.fact = fact
        self.supportingEventIDs = supportingDetailsRemoved ? [] : supportingEventIDs
        self.retainedAfterCorrection = retainedAfterCorrection
        self.supportingDetailsRemoved = supportingDetailsRemoved
        self.hiddenAt = hiddenAt
    }

    fileprivate func settingHidden(at instant: Instant?) -> Self {
        Self(fact: fact, supportingEventIDs: supportingEventIDs, retainedAfterCorrection: retainedAfterCorrection,
             supportingDetailsRemoved: supportingDetailsRemoved, hiddenAt: instant)
    }
}

public enum AwardCollectionError: Error, Equatable, Sendable {
    case foreignWorkspace, duplicateAward, duplicateMilestone, missingAward
}

/// A local collection of supplied earned facts and their display preferences.
public struct AwardCollection: Equatable, Sendable {
    public let workspaceID: WorkspaceID
    public let awards: [EarnedAward]

    public init(workspaceID: WorkspaceID, awards: [EarnedAward] = []) throws {
        guard awards.allSatisfy({ $0.fact.workspaceID == workspaceID }) else { throw AwardCollectionError.foreignWorkspace }
        guard Set(awards.map(\.fact.id)).count == awards.count else { throw AwardCollectionError.duplicateAward }
        guard Set(awards.map(\.fact.rule)).count == awards.count else { throw AwardCollectionError.duplicateMilestone }
        self.workspaceID = workspaceID
        self.awards = awards
    }

    public var visibleAwards: [EarnedAward] { awards.filter { $0.hiddenAt == nil } }

    public func settingHidden(_ id: RecordID, at instant: Instant?) throws -> Self {
        guard let index = awards.firstIndex(where: { $0.fact.id == id }) else { throw AwardCollectionError.missingAward }
        var updated = awards
        updated[index] = updated[index].settingHidden(at: instant)
        return try Self(workspaceID: workspaceID, awards: updated)
    }
}
