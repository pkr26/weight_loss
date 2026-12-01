import DomainTypes
import Foundation

public enum FastingClockReviewReason: Equatable, Sendable {
    case observationBeforeStart
    case backwardClockChange
}
public enum FastingClockReviewState: Equatable, Sendable {
    case monitoring
    case reviewRequired(FastingClockReviewReason)
}
public enum FastingClockReviewError: Error, Equatable, Sendable {
    case reviewRequired
    case invalidTarget
    case arithmeticOverflow
    case unavailable
}

/// A value-semantic latch, not persisted state or an authorization boundary.
/// Callers must retain and enforce the returned value, including the warning,
/// before ordinary protected updates or commits. Recovery UX must still offer
/// an immediately accessible safe stopping action. If the end instant is
/// uncertain, preserve a review-needed candidate rather than inventing a time
/// or requiring continued fasting. This value does not implement that UX.
/// A caller can discard or reconstruct this value. This type has no session or
/// workspace identity; integration must durably bind and enforce the warning
/// against the correct session and workspace. An explicit reviewed recovery
/// flow is separate.
/// Forward jumps and backward changes hidden between samples remain undetected.
public struct FastingClockReviewLatch: Equatable, Sendable {
    public let startedAt: Instant
    public let targetSeconds: Int64?
    public let lastAccepted: FastingClockObservation?
    public let state: FastingClockReviewState

    /// Nil while review is required; any retained last projection is historical,
    /// not a current clock reading.
    public var currentProjection: FastingTimerProjection? {
        guard state == .monitoring else { return nil }
        return lastAccepted?.projection
    }

    /// An initial before-start sample latches review with no accepted sample.
    /// Invalid/overflowing targets fail as input errors before clock assessment.
    public init(startedAt: Instant, observed: Instant, targetSeconds: Int64? = nil) throws {
        do { _ = try FastingTimerProjection.project(start: startedAt, observed: startedAt, targetSeconds: targetSeconds) }
        catch let error as TimerProjectionError { throw Self.mapProjection(error) }
        if observed < startedAt {
            self.init(startedAt: startedAt, targetSeconds: targetSeconds, lastAccepted: nil,
                      state: .reviewRequired(.observationBeforeStart))
        } else {
            let accepted = try Self.observation(startedAt: startedAt, observed: observed, targetSeconds: targetSeconds)
            self.init(startedAt: startedAt, targetSeconds: targetSeconds, lastAccepted: accepted, state: .monitoring)
        }
    }

    private init(startedAt: Instant, targetSeconds: Int64?, lastAccepted: FastingClockObservation?, state: FastingClockReviewState) {
        self.startedAt = startedAt; self.targetSeconds = targetSeconds; self.lastAccepted = lastAccepted; self.state = state
    }

    /// Returns a latched warning for a clock regression. Further observations
    /// cannot clear it; there is no automatic correction or end transition.
    public func observing(_ observed: Instant) throws -> Self {
        guard state == .monitoring else { throw FastingClockReviewError.reviewRequired }
        guard let accepted = lastAccepted else { throw FastingClockReviewError.unavailable }
        do {
            let next = try accepted.observing(observed)
            return Self(startedAt: startedAt, targetSeconds: targetSeconds, lastAccepted: next, state: .monitoring)
        } catch let error as FastingClockObservationError {
            switch error {
            case .observationBeforeStart:
                return Self(startedAt: startedAt, targetSeconds: targetSeconds, lastAccepted: accepted,
                            state: .reviewRequired(.observationBeforeStart))
            case .backwardClockChange:
                return Self(startedAt: startedAt, targetSeconds: targetSeconds, lastAccepted: accepted,
                            state: .reviewRequired(.backwardClockChange))
            case .invalidTarget: throw FastingClockReviewError.invalidTarget
            case .arithmeticOverflow: throw FastingClockReviewError.arithmeticOverflow
            }
        } catch { throw FastingClockReviewError.unavailable }
    }

    /// Explicit target changes retain the last sample and cannot clear a latch.
    public func withTarget(_ seconds: Int64?) throws -> Self {
        guard state == .monitoring else { throw FastingClockReviewError.reviewRequired }
        guard let accepted = lastAccepted else { throw FastingClockReviewError.unavailable }
        do {
            let next = try accepted.withTarget(seconds)
            return Self(startedAt: startedAt, targetSeconds: seconds, lastAccepted: next, state: .monitoring)
        } catch let error as FastingClockObservationError {
            switch error {
            case .invalidTarget: throw FastingClockReviewError.invalidTarget
            case .arithmeticOverflow: throw FastingClockReviewError.arithmeticOverflow
            case .observationBeforeStart, .backwardClockChange: throw FastingClockReviewError.unavailable
            }
        } catch { throw FastingClockReviewError.unavailable }
    }

    private static func observation(startedAt: Instant, observed: Instant, targetSeconds: Int64?) throws -> FastingClockObservation {
        do { return try FastingClockObservation(startedAt: startedAt, observed: observed, targetSeconds: targetSeconds) }
        catch let error as FastingClockObservationError {
            switch error {
            case .invalidTarget: throw FastingClockReviewError.invalidTarget
            case .arithmeticOverflow: throw FastingClockReviewError.arithmeticOverflow
            case .observationBeforeStart, .backwardClockChange: throw FastingClockReviewError.unavailable
            }
        } catch { throw FastingClockReviewError.unavailable }
    }
    private static func mapProjection(_ error: TimerProjectionError) -> FastingClockReviewError {
        switch error {
        case .invalidTarget: return .invalidTarget
        case .arithmeticOverflow: return .arithmeticOverflow
        case .observationBeforeStart: return .unavailable
        }
    }
}
