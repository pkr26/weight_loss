import DomainTypes
import Foundation

public enum TimerProjectionError: Error, Equatable, Sendable {
    /// The observed wall-clock instant precedes the recorded start.
    case observationBeforeStart
    case invalidTarget
    case arithmeticOverflow
}

public enum TimerTargetProgress: Equatable, Sendable {
    case remaining(milliseconds: Int64)
    case reached
}

/// A display projection only: reaching a target does not end a fast.
/// This stateless calculation cannot detect a backward clock change that still
/// remains after the start; a caller must compare successive observations.
public struct FastingTimerProjection: Equatable, Sendable {
    public let elapsedMilliseconds: Int64
    public let targetProgress: TimerTargetProgress?

    /// Durations are absolute elapsed time. Target seconds are supplied by the
    /// caller, not recommended or clinically validated here. Zero is accepted
    /// as a mathematical boundary; negative targets are invalid.
    public static func project(start: Instant, observed: Instant, targetSeconds: Int64? = nil) throws -> Self {
        guard observed >= start else { throw TimerProjectionError.observationBeforeStart }
        let (elapsed, elapsedOverflow) = observed.millisecondsSince1970.subtractingReportingOverflow(start.millisecondsSince1970)
        guard !elapsedOverflow else { throw TimerProjectionError.arithmeticOverflow }
        guard let targetSeconds else { return Self(elapsedMilliseconds: elapsed, targetProgress: nil) }
        guard targetSeconds >= 0 else { throw TimerProjectionError.invalidTarget }
        let (targetMilliseconds, targetOverflow) = targetSeconds.multipliedReportingOverflow(by: 1_000)
        guard !targetOverflow else { throw TimerProjectionError.arithmeticOverflow }
        if elapsed >= targetMilliseconds {
            return Self(elapsedMilliseconds: elapsed, targetProgress: .reached)
        }
        // Both values are nonnegative and elapsed is strictly below target.
        return Self(elapsedMilliseconds: elapsed, targetProgress: .remaining(milliseconds: targetMilliseconds - elapsed))
    }
}
