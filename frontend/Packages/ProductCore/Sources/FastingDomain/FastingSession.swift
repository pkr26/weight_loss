import DomainTypes
import Foundation

public enum FastingSessionError: Error, Equatable, Sendable {
    case startInFuture
    case observationBeforeStart
    case endNotAfterStart
    case endInFuture
    case alreadyCompleted
    case invalidTarget
    case arithmeticOverflow
}

public enum FastingSessionState: Equatable, Sendable {
    case active
    case completed(end: Instant, reason: FastEndReason?)
}

/// One value-semantic session. No persistence, eligibility or automatic end is
/// implied. Caller-supplied targets are mathematical inputs, not guidance.
public struct FastingSession: Equatable, Sendable {
    public let id: RecordID
    public let workspaceID: WorkspaceID
    public let startedAt: Instant
    public let targetSeconds: Int64?
    public let state: FastingSessionState

    private init(id: RecordID, workspaceID: WorkspaceID, startedAt: Instant,
                 targetSeconds: Int64?, state: FastingSessionState) {
        self.id = id; self.workspaceID = workspaceID; self.startedAt = startedAt
        self.targetSeconds = targetSeconds; self.state = state
    }

    /// Starting later than the observed instant is a clock-review error. This
    /// pure model cannot detect every clock adjustment without prior observations.
    public static func start(id: RecordID, workspaceID: WorkspaceID, at start: Instant,
                             observed: Instant, targetSeconds: Int64? = nil) throws -> Self {
        guard start <= observed else { throw FastingSessionError.startInFuture }
        try validateTarget(targetSeconds, start: start)
        return Self(id: id, workspaceID: workspaceID, startedAt: start, targetSeconds: targetSeconds, state: .active)
    }

    /// Changing or clearing a target does not alter session identity or start.
    public func withTarget(_ seconds: Int64?) throws -> Self {
        guard state == .active else { throw FastingSessionError.alreadyCompleted }
        try Self.validateTarget(seconds, start: startedAt)
        return Self(id: id, workspaceID: workspaceID, startedAt: startedAt, targetSeconds: seconds, state: .active)
    }

    /// Reaching the target only changes the projection; it does not end a session.
    public func timer(observed: Instant) throws -> FastingTimerProjection {
        guard state == .active else { throw FastingSessionError.alreadyCompleted }
        do { return try FastingTimerProjection.project(start: startedAt, observed: observed, targetSeconds: targetSeconds) }
        catch let error as TimerProjectionError { throw Self.map(error) }
    }

    /// An early end needs neither a target nor a reason. End is explicit, must
    /// follow start and cannot occur after the caller's observed instant.
    /// The proposed 0.4.0 FastEndPayload profile permits an absent reason.
    /// A future transport mapping must preserve user intent; it must not invent
    /// a reason or prevent a safe local stop when the user supplied none.
    public func ending(at end: Instant, observed: Instant, reason: FastEndReason? = nil) throws -> Self {
        guard state == .active else { throw FastingSessionError.alreadyCompleted }
        guard observed >= startedAt else { throw FastingSessionError.observationBeforeStart }
        guard end > startedAt else { throw FastingSessionError.endNotAfterStart }
        guard end <= observed else { throw FastingSessionError.endInFuture }
        do { _ = try FastingTimerProjection.project(start: startedAt, observed: end) }
        catch let error as TimerProjectionError { throw Self.map(error) }
        return Self(id: id, workspaceID: workspaceID, startedAt: startedAt, targetSeconds: targetSeconds,
                    state: .completed(end: end, reason: reason))
    }

    /// Completed duration is recomputed from the original start and end, with
    /// millisecond precision; active sessions have no completed duration.
    public func completedDurationMilliseconds() throws -> Int64? {
        guard case .completed(let end, _) = state else { return nil }
        do { return try FastingTimerProjection.project(start: startedAt, observed: end).elapsedMilliseconds }
        catch let error as TimerProjectionError { throw Self.map(error) }
    }

    private static func validateTarget(_ seconds: Int64?, start: Instant) throws {
        do { _ = try FastingTimerProjection.project(start: start, observed: start, targetSeconds: seconds) }
        catch let error as TimerProjectionError { throw map(error) }
    }
    private static func map(_ error: TimerProjectionError) -> FastingSessionError {
        switch error {
        case .observationBeforeStart: return .observationBeforeStart
        case .invalidTarget: return .invalidTarget
        case .arithmeticOverflow: return .arithmeticOverflow
        }
    }
}
