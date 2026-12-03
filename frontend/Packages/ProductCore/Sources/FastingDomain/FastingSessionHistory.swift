import DomainTypes
import Foundation

public enum FastingSessionHistoryError: Error, Equatable, Sendable {
    case foreignWorkspace
    case duplicateID
    case multipleActive
    case overlappingIntervals
    case missingSession
}

/// Validates supplied, nondeleted session values within one workspace. This is
/// not persistence, concurrent-write control, eligibility, or a correction
/// authorization policy. Deleted/tombstone records are not modeled here.
public struct FastingSessionHistory: Equatable, Sendable {
    public let workspaceID: WorkspaceID
    /// Preserves caller order; validation does not reorder or modify sessions.
    public let sessions: [FastingSession]

    public init(workspaceID: WorkspaceID, sessions: [FastingSession] = []) throws {
        try Self.validate(workspaceID: workspaceID, sessions: sessions)
        self.init(workspaceID: workspaceID, validatedSessions: sessions)
    }

    private init(workspaceID: WorkspaceID, validatedSessions: [FastingSession]) {
        self.workspaceID = workspaceID
        self.sessions = validatedSessions
    }

    public func session(id: RecordID) -> FastingSession? {
        sessions.first { $0.id == id }
    }

    /// Filters by raw instants while preserving this history's workspace and order.
    public func overlapping(_ interval: Range<Instant>) -> Self {
        guard !interval.isEmpty else { return Self(workspaceID: workspaceID, validatedSessions: []) }
        let matching = sessions.filter { session in
            guard session.startedAt < interval.upperBound else { return false }
            switch session.state {
            case .active:
                return true
            case .completed(let end, _):
                return interval.lowerBound < end
            }
        }
        // A subset of the validated history retains all workspace and interval invariants.
        return Self(workspaceID: workspaceID, validatedSessions: matching)
    }

    public func adding(_ session: FastingSession) throws -> Self {
        try Self(workspaceID: workspaceID, sessions: sessions + [session])
    }

    /// Explicitly replaces an existing same-ID value in place. Any correction,
    /// transition authorization, stale-revision check and persistence belongs
    /// to a future command layer. The supplied instants are never altered.
    public func replacing(_ session: FastingSession) throws -> Self {
        guard session.workspaceID == workspaceID else { throw FastingSessionHistoryError.foreignWorkspace }
        guard let index = sessions.firstIndex(where: { $0.id == session.id }) else {
            throw FastingSessionHistoryError.missingSession
        }
        var candidate = sessions
        candidate[index] = session
        return try Self(workspaceID: workspaceID, sessions: candidate)
    }

    private static func validate(workspaceID: WorkspaceID, sessions: [FastingSession]) throws {
        guard sessions.allSatisfy({ $0.workspaceID == workspaceID }) else { throw FastingSessionHistoryError.foreignWorkspace }
        guard Set(sessions.map(\.id)).count == sessions.count else { throw FastingSessionHistoryError.duplicateID }
        guard sessions.filter({ $0.state == .active }).count <= 1 else { throw FastingSessionHistoryError.multipleActive }
        let ordered = sessions.sorted { $0.startedAt < $1.startedAt }
        for (earlier, later) in zip(ordered, ordered.dropFirst()) {
            switch earlier.state {
            case .active:
                // Active has no finite end, even at Instant's maximum value.
                throw FastingSessionHistoryError.overlappingIntervals
            case .completed(let end, _):
                guard end <= later.startedAt else { throw FastingSessionHistoryError.overlappingIntervals }
            }
        }
    }
}
