import DomainTypes
import Foundation

/// The two clock errors require review rather than an automatic correction.
public enum FastingClockObservationError: Error, Equatable, Sendable {
    case observationBeforeStart
    case backwardClockChange
    case invalidTarget
    case arithmeticOverflow
}

/// An immutable sequence of accepted wall-clock samples for a timer. A rejected
/// observation leaves the original value unchanged and never ends a fast.
/// On either clock error, callers must stop ordinary observation and commits
/// until a separate explicit clock-review/recovery flow resolves the warning.
/// This value cannot prevent a caller from discarding a warning and retrying.
/// Forward jumps and backward changes that recover between samples cannot be
/// detected from wall-clock samples alone; monotonic/reboot policy is separate.
public struct FastingClockObservation: Equatable, Sendable {
    public let startedAt: Instant
    public let lastObserved: Instant
    public let targetSeconds: Int64?
    public let projection: FastingTimerProjection

    /// Initializes from one accepted sample; no previous observation exists.
    /// The optional target is caller-provided, not a recommendation.
    public init(startedAt: Instant, observed: Instant, targetSeconds: Int64? = nil) throws {
        let projection = try Self.project(startedAt: startedAt, observed: observed, targetSeconds: targetSeconds)
        self.startedAt = startedAt
        lastObserved = observed
        self.targetSeconds = targetSeconds
        self.projection = projection
    }

    /// Equal samples are allowed. Backward samples require review and do not
    /// change the last accepted observation, even if still after the start.
    public func observing(_ observed: Instant) throws -> Self {
        guard observed >= startedAt else { throw FastingClockObservationError.observationBeforeStart }
        guard observed >= lastObserved else { throw FastingClockObservationError.backwardClockChange }
        return try Self(startedAt: startedAt, observed: observed, targetSeconds: targetSeconds)
    }

    /// Explicitly changing a target does not reset or advance the last sample.
    public func withTarget(_ seconds: Int64?) throws -> Self {
        try Self(startedAt: startedAt, observed: lastObserved, targetSeconds: seconds)
    }

    private static func project(startedAt: Instant, observed: Instant, targetSeconds: Int64?) throws -> FastingTimerProjection {
        do { return try FastingTimerProjection.project(start: startedAt, observed: observed, targetSeconds: targetSeconds) }
        catch let error as TimerProjectionError {
            switch error {
            case .observationBeforeStart: throw FastingClockObservationError.observationBeforeStart
            case .invalidTarget: throw FastingClockObservationError.invalidTarget
            case .arithmeticOverflow: throw FastingClockObservationError.arithmeticOverflow
            }
        }
    }
}
