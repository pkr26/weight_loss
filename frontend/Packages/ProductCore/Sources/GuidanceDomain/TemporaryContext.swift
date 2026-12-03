import DomainTypes
import Foundation

public enum ContextPurpose: Hashable, Sendable {
    case planning, foodSuggestions, reminders, coach
}

public enum ContextConstraintKind: Equatable, Sendable {
    case travel, shiftWork, busyPeriod, illnessOrRecovery, scheduleConstraint
}

public enum ContextPreferenceSource: Equatable, Sendable {
    case userDeclared, userAcceptedProposal
}

public struct TemporaryContextConstraint: Equatable, Sendable {
    public let id: RecordID
    public let workspaceID: WorkspaceID
    public let kind: ContextConstraintKind
    public let startsAt: Instant
    public let endsAt: Instant
    public let eventTimeZoneID: String
    public let source: ContextPreferenceSource
    public let lastConfirmedAt: Instant
    fileprivate private(set) var purposeScopes: Set<ContextPurpose>

    public init?(id: RecordID, workspaceID: WorkspaceID, kind: ContextConstraintKind,
                 startsAt: Instant, endsAt: Instant, eventTimeZone: TimeZone,
                 source: ContextPreferenceSource, lastConfirmedAt: Instant, purposeScopes: Set<ContextPurpose>) {
        guard startsAt < endsAt else { return nil }
        self.id = id
        self.workspaceID = workspaceID
        self.kind = kind
        self.startsAt = startsAt
        self.endsAt = endsAt
        self.eventTimeZoneID = eventTimeZone.identifier
        self.source = source
        self.lastConfirmedAt = lastConfirmedAt
        self.purposeScopes = purposeScopes
    }

    fileprivate func scoped(to purpose: ContextPurpose) -> Self {
        var result = self
        result.purposeScopes = [purpose]
        return result
    }
}

public enum TemporaryContextError: Error, Equatable, Sendable {
    case foreignWorkspace, duplicateConstraint
}

public struct TemporaryContextResolution: Equatable, Sendable {
    public let workspaceID: WorkspaceID
    public let purpose: ContextPurpose
    public let evaluatedAt: Instant
    public let active: [TemporaryContextConstraint]
    public let nextTransitionAt: Instant?
}

/// A scoped local observation of the supplied context. Cloud permissions are checked separately.
public struct TemporaryContext: Sendable {
    public let workspaceID: WorkspaceID
    private let constraints: [TemporaryContextConstraint]

    public init(workspaceID: WorkspaceID, constraints: [TemporaryContextConstraint] = []) throws {
        guard constraints.allSatisfy({ $0.workspaceID == workspaceID }) else { throw TemporaryContextError.foreignWorkspace }
        guard Set(constraints.map(\.id)).count == constraints.count else { throw TemporaryContextError.duplicateConstraint }
        self.workspaceID = workspaceID
        self.constraints = constraints.sorted { lhs, rhs in
            if lhs.startsAt != rhs.startsAt { return lhs.startsAt < rhs.startsAt }
            return lhs.id.rawValue.uuidString < rhs.id.rawValue.uuidString
        }
    }

    public func resolve(for purpose: ContextPurpose, at instant: Instant) -> TemporaryContextResolution {
        var active: [TemporaryContextConstraint] = []
        var nextTransition: Instant?
        for constraint in constraints where constraint.purposeScopes.contains(purpose) && instant < constraint.endsAt {
            let boundary: Instant
            if constraint.startsAt <= instant {
                active.append(constraint.scoped(to: purpose))
                boundary = constraint.endsAt
            } else {
                boundary = constraint.startsAt
            }
            nextTransition = min(nextTransition ?? boundary, boundary)
        }
        return TemporaryContextResolution(workspaceID: workspaceID, purpose: purpose, evaluatedAt: instant,
                                          active: active, nextTransitionAt: nextTransition)
    }
}
