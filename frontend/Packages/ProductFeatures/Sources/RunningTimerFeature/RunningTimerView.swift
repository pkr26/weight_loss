import DesignSystem
import DomainTypes
import FastingDomain
import SwiftUI

/// A standalone presentation. The caller owns validated state and End handling.
/// No timer, persistence, eligibility or automatic completion is performed here.
public struct RunningTimerView: View {
    public let state: RunningTimerState
    private let onEnd: () -> Void
    @Environment(\.colorScheme) private var colorScheme
    @Environment(\.locale) private var locale

    public init(state: RunningTimerState, onEnd: @escaping () -> Void) {
        self.state = state
        self.onEnd = onEnd
    }

    public var body: some View {
        VStack(spacing: 0) {
            ScrollView {
                VStack(alignment: .leading, spacing: DesignSpacing.large) {
                    HStack(spacing: DesignSpacing.small) {
                        Image(systemName: "clock")
                            .accessibilityHidden(true)
                        Text("timer.title", bundle: .module)
                            .font(DesignTypography.headline)
                    }
                    .foregroundStyle(DesignColor.textPrimary.color(for: colorScheme))
                    VStack(alignment: .leading, spacing: DesignSpacing.standard) {
                        content
                    }
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .padding(DesignSpacing.large)
                    .background(DesignColor.surface.color(for: colorScheme),
                                in: RoundedRectangle(cornerRadius: DesignRadius.card))
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(DesignSpacing.large)
            }
            Button(action: onEnd) {
                Text("timer.end", bundle: .module)
                    .font(DesignTypography.headline)
                    .multilineTextAlignment(.center)
                    .frame(maxWidth: .infinity, minHeight: 44)
                    .padding(.horizontal, DesignSpacing.standard)
                    .foregroundStyle(DesignColor.onAccent.color(for: colorScheme))
                    .background(DesignColor.accent.color(for: colorScheme),
                                in: RoundedRectangle(cornerRadius: DesignRadius.primaryAction))
                    .contentShape(Rectangle())
            }
            .buttonStyle(.plain)
            .accessibilityIdentifier("timer.end")
            .padding(.horizontal, DesignSpacing.large)
            .padding(.vertical, DesignSpacing.standard)
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(DesignColor.background.color(for: colorScheme))
    }

    @ViewBuilder private var content: some View {
        switch TimerContent(state: state) {
        case .clockReview:
            VStack(alignment: .leading, spacing: DesignSpacing.small) {
                Text("timer.review_title", bundle: .module)
                    .font(DesignTypography.title2)
                Text("timer.review_body", bundle: .module)
                    .font(DesignTypography.body)
            }
            .foregroundStyle(DesignColor.textPrimary.color(for: colorScheme))
            .accessibilityElement(children: .combine)
            .accessibilityIdentifier("timer.review")
        case .remainingUnavailable:
            Text("timer.remaining_unavailable", bundle: .module)
                .font(DesignTypography.body)
                .foregroundStyle(DesignColor.textPrimary.color(for: colorScheme))
                .accessibilityIdentifier("timer.unavailable")
        case .duration(let milliseconds, let mode, let reached):
            VStack(alignment: .leading, spacing: DesignSpacing.small) {
                Text(mode == .elapsed ? "timer.elapsed" : "timer.remaining", bundle: .module)
                    .font(DesignTypography.callout)
                    .foregroundStyle(DesignColor.textSecondary.color(for: colorScheme))
                Text(verbatim: TimerDurationFormatter.text(milliseconds: milliseconds, mode: mode, locale: locale, wide: false))
                    .font(DesignTypography.timer)
                    .foregroundStyle(DesignColor.textPrimary.color(for: colorScheme))
                    .fixedSize(horizontal: false, vertical: true)
            }
            .accessibilityElement(children: .ignore)
            .accessibilityLabel(Text(mode == .elapsed ? "timer.elapsed" : "timer.remaining", bundle: .module))
            .accessibilityValue(Text(verbatim: TimerDurationFormatter.text(milliseconds: milliseconds, mode: mode, locale: locale, wide: true)))
            .accessibilityIdentifier("timer.duration")
            if reached {
                Text("timer.target_reached", bundle: .module)
                    .font(DesignTypography.body)
                    .foregroundStyle(DesignColor.textPrimary.color(for: colorScheme))
                    .accessibilityIdentifier("timer.status")
            }
        }
    }
}

#if DEBUG
#Preview("Synthetic · elapsed") {
    let start = Instant(millisecondsSince1970: 0)!
    let observed = Instant(millisecondsSince1970: 12_345_000)!
    let projection = try! FastingTimerProjection.project(start: start, observed: observed, targetSeconds: 18_000)
    RunningTimerView(state: .running(projection: projection, mode: .elapsed), onEnd: {})
}
#Preview("Synthetic · clock review · large text") {
    RunningTimerView(state: .clockReview, onEnd: {})
        .preferredColorScheme(.dark)
        .environment(\.dynamicTypeSize, .accessibility3)
}
#endif
