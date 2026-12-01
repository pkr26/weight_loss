import SwiftUI
import Foundation
import DomainTypes
import FastingDomain
import FastingCorrectionFeature
import DesignSystem

private struct Snapshot: Equatable {
    let history: FastingSessionHistory
    let revision: UInt64
}
private struct Selection: Equatable {
    let session: FastingSession
    let snapshot: Snapshot
}

/// Standalone list of supplied sessions. Proposals and End are caller-owned;
/// this view does not save, delete, start, stop, or synchronize a fast.
public struct FastingHistoryView: View {
    private let history: FastingSessionHistory
    private let revision: UInt64
    private let observed: Instant
    private let timeZoneIdentifier: String
    private let clockState: FastingClockReviewState
    private let onPropose: (FastingCorrectionIntent) -> Void
    private let onEndFast: (RecordID) -> Void
#if DEBUG
    private let resolver: (@Sendable (LocalCivilTime, String) async throws -> LocalCivilTimeResolution)?
    private let confirmationBarrier: @Sendable () async -> Void
#endif
    @State private var latest: Snapshot
    @State private var selection: Selection?
    @State private var stale = false
    @State private var submitted = false
    @State private var warning: FastingClockReviewState
    @Environment(\.locale) private var locale
    @Environment(\.colorScheme) private var colorScheme

    public init(history: FastingSessionHistory, revision: UInt64, observed: Instant,
                timeZoneIdentifier: String, clockState: FastingClockReviewState,
                onPropose: @escaping (FastingCorrectionIntent) -> Void,
                onEndFast: @escaping (RecordID) -> Void) {
        self.history = history; self.revision = revision; self.observed = observed
        self.timeZoneIdentifier = timeZoneIdentifier; self.clockState = clockState
        self.onPropose = onPropose; self.onEndFast = onEndFast
        _latest = State(initialValue: Snapshot(history: history, revision: revision))
        _warning = State(initialValue: clockState)
#if DEBUG
        resolver = nil; confirmationBarrier = {}
#endif
    }
#if DEBUG
    public init(history: FastingSessionHistory, revision: UInt64, observed: Instant,
                timeZoneIdentifier: String, clockState: FastingClockReviewState,
                resolveForTesting: @escaping @Sendable (LocalCivilTime, String) async throws -> LocalCivilTimeResolution,
                beforeConfirmationForTesting: @escaping @Sendable () async -> Void = {},
                onPropose: @escaping (FastingCorrectionIntent) -> Void, onEndFast: @escaping (RecordID) -> Void) {
        self.history = history; self.revision = revision; self.observed = observed
        self.timeZoneIdentifier = timeZoneIdentifier; self.clockState = clockState
        self.onPropose = onPropose; self.onEndFast = onEndFast
        _latest = State(initialValue: Snapshot(history: history, revision: revision))
        _warning = State(initialValue: clockState)
        resolver = resolveForTesting; confirmationBarrier = beforeConfirmationForTesting
    }
#endif
    private var snapshot: Snapshot { Snapshot(history: history, revision: revision) }
    private var active: FastingSession? { history.sessions.first { $0.state == .active } }
    private var effectiveWarning: FastingClockReviewState { clockState != .monitoring ? clockState : warning }
    private var rows: [FastingSession] { HistoryPresentation.ordered(history.sessions) }

    public var body: some View {
        Group {
            if let selection {
                let invalid = stale || snapshot != selection.snapshot
                ZStack {
                    editor(selection)
                        .opacity(invalid || submitted ? 0 : 1)
                        .allowsHitTesting(!invalid && !submitted)
                        .accessibilityHidden(invalid || submitted)
                    if invalid { statusPage("history.stale", id: "history.stale") }
                    else if submitted { statusPage("history.submitted", id: "history.submitted") }
                }
            } else { historyList }
        }
        .background(DesignColor.background.color(for: colorScheme))
        .onChange(of: snapshot) { _, newValue in
            latest = newValue
            if let selection, newValue != selection.snapshot { stale = true }
        }
        .onChange(of: clockState) { _, value in if value != .monitoring { warning = value } }
    }
    private var historyList: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 20) {
                    Text("history.title", bundle: .module).font(.title2.bold())
                    if effectiveWarning != .monitoring {
                        Text("history.warning", bundle: .module).accessibilityIdentifier("history.warning")
                    }
                    Text(verbatim: timeZoneIdentifier).accessibilityIdentifier("history.zone")
                    if rows.isEmpty { Text("history.empty", bundle: .module).accessibilityIdentifier("history.empty") }
                    else {
                        ForEach(Array(rows.enumerated()), id: \.element.id) { index, session in
                            Button {
                                stale = false; submitted = false
                                selection = Selection(session: session, snapshot: snapshot)
                            } label: { row(session) }
                                .buttonStyle(.plain).accessibilityIdentifier("history.row.\(index)")
                        }
                    }
            }.frame(maxWidth: .infinity, alignment: .leading).padding(20)
        }
        .safeAreaInset(edge: .bottom, spacing: 0) {
            endButton.background(DesignColor.background.color(for: colorScheme))
        }
    }
    private func row(_ session: FastingSession) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            Text(session.state == .active ? "history.active" : "history.completed", bundle: .module).font(.headline)
            Text("history.start", bundle: .module) + Text(verbatim: ": \(display(session.startedAt))")
            if case .completed(let end, _) = session.state {
                Text("history.finish", bundle: .module) + Text(verbatim: ": \(display(end))")
            }
            Text("history.edit", bundle: .module).foregroundStyle(DesignColor.accent.color(for: colorScheme))
        }
        .frame(maxWidth: .infinity, alignment: .leading).padding(16)
        .background(DesignColor.surface.color(for: colorScheme), in: RoundedRectangle(cornerRadius: DesignRadius.card))
        .contentShape(Rectangle())
        .accessibilityElement(children: .combine)
    }
    private func display(_ instant: Instant) -> String {
        HistoryPresentation.timestamp(instant, zone: timeZoneIdentifier, locale: locale)
            ?? String(localized: "history.unavailable", bundle: .module)
    }
    @ViewBuilder private func editor(_ selected: Selection) -> some View {
#if DEBUG
        if let resolver {
            FastingHistoryCorrectionView(history: history, expected: selected.session, observed: observed,
                timeZoneIdentifier: timeZoneIdentifier, clockState: effectiveWarning, revision: revision,
                resolveForTesting: resolver, beforeConfirmationForTesting: confirmationBarrier,
                onConfirm: { proposal in accept(proposal, selection: selected) }, onCancel: close, onEndFast: endActive)
        } else {
            regularEditor(selected)
        }
#else
        regularEditor(selected)
#endif
    }
    private func regularEditor(_ selected: Selection) -> some View {
        FastingHistoryCorrectionView(history: history, expected: selected.session, observed: observed,
            timeZoneIdentifier: timeZoneIdentifier, clockState: effectiveWarning, revision: revision,
            onConfirm: { proposal in accept(proposal, selection: selected) }, onCancel: close, onEndFast: endActive)
    }
    private func accept(_ proposal: FastingCorrectionIntent, selection expected: Selection) {
        guard !stale, !submitted, selection == expected, latest == expected.snapshot,
              effectiveWarning == .monitoring, proposal.expectedRevision == expected.snapshot.revision else { return }
        submitted = true
        onPropose(proposal)
    }
    private func close() { selection = nil; stale = false; submitted = false }
    private func endActive() {
        // The integrating caller must revalidate this identity against its live store.
        if let id = active?.id { onEndFast(id) }
    }
    private var endButton: some View {
        Group {
            if active != nil {
                Button(action: endActive) { Text("history.end", bundle: .module).frame(maxWidth: .infinity, minHeight: 44) }
                    .accessibilityIdentifier("history.end").padding(.horizontal, 20).padding(.vertical, 8)
            }
        }
    }
    private func statusPage(_ key: LocalizedStringKey, id: String) -> some View {
        VStack(spacing: 0) {
            ScrollView {
                VStack(alignment: .leading, spacing: 20) {
                    Text("history.title", bundle: .module).font(.title2.bold())
                    if effectiveWarning != .monitoring { Text("history.warning", bundle: .module).accessibilityIdentifier("history.warning") }
                    Text(key, bundle: .module).accessibilityIdentifier(id)
                    Button(action: close) { Text("history.back", bundle: .module).frame(maxWidth: .infinity, minHeight: 44) }
                        .accessibilityIdentifier("history.back")
                }.frame(maxWidth: .infinity, alignment: .leading).padding(20)
            }
            endButton
        }
    }
}

// Formatting uses supplied absolute instants, never changes their value.
enum HistoryPresentation {
    static func ordered(_ sessions: [FastingSession]) -> [FastingSession] {
        sessions.sorted { $0.startedAt > $1.startedAt }
    }
    static func timestamp(_ instant: Instant, zone: String, locale: Locale) -> String? {
        guard let timeZone = TimeZone(identifier: zone) else { return nil }
        let date = Date(timeIntervalSince1970: Double(instant.millisecondsSince1970) / 1_000)
        var calendar = Calendar(identifier: .gregorian); calendar.timeZone = timeZone
        let formatter = DateFormatter(); formatter.locale = locale; formatter.timeZone = timeZone
        formatter.calendar = calendar; formatter.dateStyle = .medium; formatter.timeStyle = .none
        let fields = calendar.dateComponents([.hour, .minute, .second], from: date)
        guard let hour = fields.hour, let minute = fields.minute, let second = fields.second else { return nil }
        let offset = timeZone.secondsFromGMT(for: date), magnitude = abs(offset)
        let fraction = Int((instant.millisecondsSince1970 % 1_000 + 1_000) % 1_000)
        return String(format: "%@  %02d:%02d:%02d.%03d UTC%@%02d:%02d:%02d", formatter.string(from: date),
                      hour, minute, second, fraction, offset < 0 ? "−" : "+",
                      magnitude / 3600, (magnitude % 3600) / 60, magnitude % 60)
    }
}
