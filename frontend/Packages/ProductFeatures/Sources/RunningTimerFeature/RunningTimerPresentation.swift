import FastingDomain
import Foundation

public enum RunningTimerMode: Equatable, Sendable { case elapsed, remaining }

/// The caller supplies either a validated projection or a clock-review state.
/// This presentation input does not start, end, persist, or assess a fast.
public enum RunningTimerState: Equatable, Sendable {
    case running(projection: FastingTimerProjection, mode: RunningTimerMode)
    case clockReview
}

enum TimerContent: Equatable {
    case duration(milliseconds: Int64, mode: RunningTimerMode, targetReached: Bool)
    case remainingUnavailable
    case clockReview

    init(state: RunningTimerState) {
        switch state {
        case .clockReview:
            self = .clockReview
        case .running(let projection, let mode):
            let reached = projection.targetProgress == .reached
            switch mode {
            case .elapsed:
                self = .duration(milliseconds: projection.elapsedMilliseconds, mode: .elapsed, targetReached: reached)
            case .remaining:
                switch projection.targetProgress {
                case .remaining(let remaining): self = .duration(milliseconds: remaining, mode: .remaining, targetReached: false)
                case .reached: self = .duration(milliseconds: 0, mode: .remaining, targetReached: true)
                case nil: self = .remainingUnavailable
                }
            }
        }
    }
}

enum TimerDurationFormatter {
    /// Elapsed floors and remaining ceilings to whole seconds. Quotient and
    /// remainder avoid overflowing even at the largest validated target.
    static func seconds(milliseconds: Int64, mode: RunningTimerMode) -> Int64 {
        let whole = milliseconds / 1_000
        return mode == .remaining && milliseconds % 1_000 != 0 ? whole + 1 : whole
    }

    static func text(milliseconds: Int64, mode: RunningTimerMode, locale: Locale, wide: Bool) -> String {
        let value = seconds(milliseconds: milliseconds, mode: mode)
        let format = Duration.UnitsFormatStyle(allowedUnits: [.days, .hours, .minutes, .seconds],
                                               width: wide ? .wide : .abbreviated,
                                               zeroValueUnits: .hide).locale(locale)
        return format.format(.seconds(value))
    }
}
