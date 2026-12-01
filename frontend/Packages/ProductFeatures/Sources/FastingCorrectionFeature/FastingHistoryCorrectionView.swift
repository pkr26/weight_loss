import SwiftUI
import Foundation
import DomainTypes
import FastingDomain
import DesignSystem

/// A proposal only. The caller must revalidate the current durable revision,
/// clock-review latch, zone rules and observation before committing it.
public struct FastingCorrectionIntent: Equatable, Sendable {
    public let correction: FastingHistoryCorrection
    public let expectedRevision: UInt64
    public let startSelection: LocalCivilTimeSelection
    public let endSelection: LocalCivilTimeSelection?
}

struct CivilDraft: Equatable, Sendable {
    var day: Date
    var hour: Int
    var minute: Int
    let second: Int
    let millisecond: Int

    static var calendar: Calendar {
        var value = Calendar(identifier: .gregorian)
        value.timeZone = TimeZone(secondsFromGMT: 0)!
        return value
    }
    static func from(_ instant: Instant, zone: String) -> CivilDraft? {
        guard let tz = TimeZone(identifier: zone) else { return nil }
        let date = Date(timeIntervalSince1970: Double(instant.millisecondsSince1970) / 1000)
        var calendar = Calendar(identifier: .gregorian); calendar.timeZone = tz
        let p = calendar.dateComponents([.year, .month, .day, .hour, .minute, .second], from: date)
        guard let year = p.year, (1800...2100).contains(year), let month = p.month, let day = p.day,
              let hour = p.hour, let minute = p.minute, let second = p.second,
              LocalCivilTimeResolver.supportedOffsets.contains(tz.secondsFromGMT(for: date)),
              let nominal = Self.calendar.date(from: DateComponents(year: year, month: month, day: day, hour: 12)) else { return nil }
        let fraction = Int((instant.millisecondsSince1970 % 1000 + 1000) % 1000)
        return CivilDraft(day: nominal, hour: hour, minute: minute, second: second, millisecond: fraction)
    }
    var civil: LocalCivilTime? {
        let p = Self.calendar.dateComponents([.year, .month, .day], from: day)
        guard let y = p.year, let m = p.month, let d = p.day else { return nil }
        return try? LocalCivilTime(year: y, month: m, day: d, hour: hour, minute: minute, second: second, millisecond: millisecond)
    }
    static var days: ClosedRange<Date> {
        calendar.date(from: DateComponents(year: 1800, month: 1, day: 1, hour: 12))!...calendar.date(from: DateComponents(year: 2100, month: 12, day: 31, hour: 12))!
    }
}
private struct Request: Equatable, Sendable { let civil: LocalCivilTime; let zone: String }
private struct Choice: Equatable, Sendable { let request: Request; let selection: LocalCivilTimeSelection }
private struct InputSnapshot: Equatable {
    let history: FastingSessionHistory
    let expected: FastingSession
    let observed: Instant
    let zone: String
    let clock: FastingClockReviewState
    let revision: UInt64
}
private typealias Resolver = @Sendable (LocalCivilTime, String) async throws -> LocalCivilTimeResolution
private let standardResolver: Resolver = { civil, zone in
    try await Task.detached(priority: .userInitiated) { try LocalCivilTimeResolver.resolve(civil, timeZoneIdentifier: zone) }.value
}

func offsetText(_ value: Int) -> String {
    let absolute = abs(value)
    let hours = absolute / 3600, minutes = (absolute % 3600) / 60, seconds = absolute % 60
    return seconds == 0 ? String(format: "UTC%@%02d:%02d", value < 0 ? "−" : "+", hours, minutes)
                        : String(format: "UTC%@%02d:%02d:%02d", value < 0 ? "−" : "+", hours, minutes, seconds)
}
private func spokenUnit(_ value: Int, _ unit: UnitDuration, locale: Locale) -> String {
    let formatter = MeasurementFormatter()
    formatter.locale = locale; formatter.unitOptions = .providedUnit; formatter.unitStyle = .long
    formatter.numberFormatter.maximumFractionDigits = 0
    return formatter.string(from: Measurement(value: Double(value), unit: unit))
}
private func offsetAccessibility(_ value: Int, locale: Locale) -> String {
    let absolute = abs(value)
    let direction = String(localized: value < 0 ? "correction.minus" : "correction.plus", bundle: .module, locale: locale)
    return String(format: String(localized: "correction.offset_accessibility", bundle: .module, locale: locale), direction,
                  spokenUnit(absolute / 3600, .hours, locale: locale),
                  spokenUnit((absolute % 3600) / 60, .minutes, locale: locale),
                  spokenUnit(absolute % 60, .seconds, locale: locale))
}
func exactText(_ instant: Instant, zone: String, locale: Locale) -> String? {
    guard let draft = CivilDraft.from(instant, zone: zone), let tz = TimeZone(identifier: zone) else { return nil }
    let date = Date(timeIntervalSince1970: Double(instant.millisecondsSince1970) / 1000)
    let formatter = DateFormatter(); formatter.locale = locale; formatter.calendar = Calendar(identifier: .gregorian)
    formatter.timeZone = tz; formatter.dateStyle = .medium; formatter.timeStyle = .none
    return String(format: "%@  %02d:%02d:%02d.%03d  %@", formatter.string(from: date), draft.hour, draft.minute, draft.second, draft.millisecond, offsetText(tz.secondsFromGMT(for: date)))
}

/// Standalone editor; confirmation submits a proposal and never saves data.
/// The caller must durably enforce clock review and provide a safe End action.
public struct FastingHistoryCorrectionView: View {
    private let history: FastingSessionHistory
    private let expected: FastingSession
    private let observed: Instant
    private let timeZoneIdentifier: String
    private let clockState: FastingClockReviewState
    private let revision: UInt64
    private let onConfirm: (FastingCorrectionIntent) -> Void
    private let onCancel: () -> Void
    private let onEndFast: () -> Void
    private let resolver: Resolver
    private let confirmationBarrier: @Sendable () async -> Void
    @State private var latestInput: InputSnapshot
    @State private var generation: UInt64 = 0
    @State private var original: FastingSession
    @State private var start: CivilDraft?
    @State private var finish: CivilDraft?
    @State private var startChoice: Choice?
    @State private var finishChoice: Choice?
    @State private var warningSeen: Bool
    @State private var validating = false
    @State private var error: String?
    @State private var closed = false
    @Environment(\.locale) private var locale
    @Environment(\.colorScheme) private var colorScheme

    public init(history: FastingSessionHistory, expected: FastingSession, observed: Instant,
                timeZoneIdentifier: String, clockState: FastingClockReviewState, revision: UInt64,
                onConfirm: @escaping (FastingCorrectionIntent) -> Void,
                onCancel: @escaping () -> Void, onEndFast: @escaping () -> Void) {
        self.init(history: history, expected: expected, observed: observed, timeZoneIdentifier: timeZoneIdentifier,
                  clockState: clockState, revision: revision, resolver: standardResolver, confirmationBarrier: {}, onConfirm: onConfirm, onCancel: onCancel, onEndFast: onEndFast)
    }
    private init(history: FastingSessionHistory, expected: FastingSession, observed: Instant,
                 timeZoneIdentifier: String, clockState: FastingClockReviewState, revision: UInt64, resolver: @escaping Resolver,
                 confirmationBarrier: @escaping @Sendable () async -> Void, onConfirm: @escaping (FastingCorrectionIntent) -> Void, onCancel: @escaping () -> Void,
                 onEndFast: @escaping () -> Void) {
        self.history = history; self.expected = expected; self.observed = observed; self.timeZoneIdentifier = timeZoneIdentifier
        self.clockState = clockState; self.revision = revision; self.resolver = resolver; self.confirmationBarrier = confirmationBarrier; self.onConfirm = onConfirm; self.onCancel = onCancel; self.onEndFast = onEndFast
        _latestInput = State(initialValue: InputSnapshot(history: history, expected: expected, observed: observed, zone: timeZoneIdentifier, clock: clockState, revision: revision))
        _original = State(initialValue: expected)
        _start = State(initialValue: CivilDraft.from(expected.startedAt, zone: timeZoneIdentifier))
        if case .completed(let end, _) = expected.state { _finish = State(initialValue: CivilDraft.from(end, zone: timeZoneIdentifier)) }
        else { _finish = State(initialValue: nil) }
        _warningSeen = State(initialValue: clockState != .monitoring)
    }
#if DEBUG
    public init(history: FastingSessionHistory, expected: FastingSession, observed: Instant,
                timeZoneIdentifier: String, clockState: FastingClockReviewState, revision: UInt64,
                resolveForTesting: @escaping @Sendable (LocalCivilTime, String) async throws -> LocalCivilTimeResolution,
                beforeConfirmationForTesting: @escaping @Sendable () async -> Void = {},
                onConfirm: @escaping (FastingCorrectionIntent) -> Void, onCancel: @escaping () -> Void, onEndFast: @escaping () -> Void) {
        self.init(history: history, expected: expected, observed: observed, timeZoneIdentifier: timeZoneIdentifier,
                  clockState: clockState, revision: revision, resolver: resolveForTesting, confirmationBarrier: beforeConfirmationForTesting, onConfirm: onConfirm, onCancel: onCancel, onEndFast: onEndFast)
    }
#endif
    private var inputSnapshot: InputSnapshot { InputSnapshot(history: history, expected: expected, observed: observed, zone: timeZoneIdentifier, clock: clockState, revision: revision) }
    private func invalidate() {
        guard generation < UInt64.max else { closed = true; return }
        generation += 1
    }
    private var review: Bool { warningSeen || clockState != .monitoring }
    private var isActive: Bool { if case .active = original.state { return true }; return false }
    private var hasActiveFast: Bool { history.sessions.contains { if case .active = $0.state { return true }; return false } }
    private func request(_ draft: CivilDraft?) -> Request? { guard let civil = draft?.civil else { return nil }; return Request(civil: civil, zone: timeZoneIdentifier) }
    private var canConfirm: Bool {
        !closed && !validating && !review && expected == original && startChoice?.request == request(start) && startChoice != nil &&
        (isActive || (finishChoice != nil && finishChoice?.request == request(finish)))
    }
    public var body: some View {
        VStack(spacing: 0) {
            ScrollView {
                VStack(alignment: .leading, spacing: 20) {
                Text("correction.title", bundle: .module).font(.title2.bold())
                if review {
                    Text(hasActiveFast ? "correction.warning_active" : "correction.warning", bundle: .module).accessibilityIdentifier("correction.warning")
                }
                Text("correction.explanation", bundle: .module)
                Text(verbatim: timeZoneIdentifier).accessibilityIdentifier("correction.zone")
                if expected != original { Text("correction.stale", bundle: .module).accessibilityIdentifier("correction.stale") }
                Group {
                    Text("correction.current", bundle: .module).font(.headline)
                    if let value = exactText(original.startedAt, zone: timeZoneIdentifier, locale: locale) {
                        Text("correction.start", bundle: .module) + Text(verbatim: ": \(value)")
                    } else { Text("correction.unavailable", bundle: .module) }
                    if case .completed(let end, _) = original.state, let value = exactText(end, zone: timeZoneIdentifier, locale: locale) {
                        Text("correction.finish", bundle: .module) + Text(verbatim: ": \(value)")
                    }
                }.accessibilityIdentifier("correction.current")
                Text("correction.proposed", bundle: .module).font(.headline)
                if let draft = Binding($start) {
                    CivilEditor(label: "correction.start", id: "correction.start", draft: draft, zone: timeZoneIdentifier, choice: $startChoice, resolver: resolver)
                } else { Text("correction.unavailable", bundle: .module) }
                if !isActive {
                    if let draft = Binding($finish) {
                        CivilEditor(label: "correction.finish", id: "correction.finish", draft: draft, zone: timeZoneIdentifier, choice: $finishChoice, resolver: resolver)
                    } else { Text("correction.unavailable", bundle: .module) }
                }
                if let error { Text(LocalizedStringKey(error), bundle: .module).accessibilityIdentifier("correction.error") }
                Button { confirm() } label: { Text(validating ? "correction.checking" : "correction.confirm", bundle: .module).frame(maxWidth: .infinity, minHeight: 44) }
                    .buttonStyle(.borderedProminent).disabled(!canConfirm).accessibilityIdentifier("correction.confirm")
                Button { closed = true; invalidate(); onCancel() } label: { Text("correction.cancel", bundle: .module).frame(maxWidth: .infinity, minHeight: 44) }
                    .accessibilityIdentifier("correction.cancel")
                }.frame(maxWidth: .infinity, alignment: .leading).padding(20)
            }
            if hasActiveFast {
                Button { closed = true; invalidate(); onEndFast() } label: {
                    Text("correction.end", bundle: .module).frame(maxWidth: .infinity, minHeight: 44)
                }
                .accessibilityIdentifier("correction.end")
                .padding(.horizontal, 20).padding(.vertical, 8)
            }
        }
        .background(DesignColor.background.color(for: colorScheme))
        .onChange(of: inputSnapshot) { _, value in
            latestInput = value; invalidate()
            if value.clock != .monitoring { warningSeen = true }
        }
        .onChange(of: start) { _, _ in invalidate() }
        .onChange(of: finish) { _, _ in invalidate() }
        .onChange(of: startChoice) { _, _ in invalidate() }
        .onChange(of: finishChoice) { _, _ in invalidate() }
        .onDisappear { closed = true; invalidate() }
    }
    private func confirm() {
        guard canConfirm, let startChoice else { return }
        let endChoice = finishChoice, snapshot = history, observation = observed, expectedAtRequest = expected
        let originalAtRequest = original, zone = timeZoneIdentifier
        let capturedInput = inputSnapshot, capturedGeneration = generation
        validating = true; error = nil
        Task {
            await confirmationBarrier()
            let result = await Task.detached(priority: .userInitiated) { () -> Result<FastingCorrectionIntent, Error> in
                do {
                    let first = try startChoice.selection.confirmedInstant(for: startChoice.request.civil, timeZoneIdentifier: zone)
                    let proposal: FastingHistoryCorrectionProposal
                    if case .active = originalAtRequest.state { proposal = .activeStart(first) }
                    else {
                        guard let endChoice else { throw LocalCivilTimeError.invalidSelection }
                        let end = try endChoice.selection.confirmedInstant(for: endChoice.request.civil, timeZoneIdentifier: zone)
                        proposal = .completedInterval(start: first, end: end)
                    }
                    let correction = FastingHistoryCorrection(expected: originalAtRequest, proposal: proposal)
                    _ = try snapshot.applying(correction, observed: observation)
                    return .success(FastingCorrectionIntent(correction: correction, expectedRevision: capturedInput.revision, startSelection: startChoice.selection, endSelection: endChoice?.selection))
                } catch { return .failure(error) }
            }.value
            validating = false
            guard !closed, !warningSeen, latestInput.clock == .monitoring, latestInput == capturedInput,
                  generation == capturedGeneration, expectedAtRequest == originalAtRequest, self.startChoice == startChoice, self.finishChoice == endChoice,
                  request(start) == startChoice.request, (isActive || request(finish) == endChoice?.request) else { return }
            switch result {
            case .success(let intent): onConfirm(intent)
            case .failure(let problem):
                if problem is LocalCivilTimeError { error = "correction.rules_changed" }
                else if problem is FastingHistoryCorrectionError { error = "correction.stale_error" }
                else { error = "correction.invalid" }
            }
        }
    }
}

private struct CivilEditor: View {
    let label: LocalizedStringKey
    let id: String
    @Binding var draft: CivilDraft
    let zone: String
    @Binding var choice: Choice?
    let resolver: Resolver
    @State private var resolution: LocalCivilTimeResolution?
    @State private var completedRequest: Request?
    @State private var failed = false
    @Environment(\.locale) private var locale
    private var request: Request? { draft.civil.map { Request(civil: $0, zone: zone) } }
    private var available: LocalCivilTimeResolution? { completedRequest == request ? resolution : nil }
    private var hour: Binding<Int> { Binding(get: { draft.hour }, set: { draft.hour = $0; choice = nil }) }
    private var minute: Binding<Int> { Binding(get: { draft.minute }, set: { draft.minute = $0; choice = nil }) }
    private var day: Binding<Date> { Binding(get: { draft.day }, set: { draft.day = $0; choice = nil }) }
    private var selected: Binding<Int?> {
        Binding(get: { choice?.request == request ? choice?.selection.utcOffsetSeconds : nil }, set: { offset in
            guard let offset, let request, let resolution = available,
                  let selection = try? resolution.selecting(utcOffsetSeconds: offset) else { choice = nil; return }
            choice = Choice(request: request, selection: selection)
        })
    }
    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text(label, bundle: .module).font(.headline)
            DatePicker(selection: day, in: CivilDraft.days, displayedComponents: .date) { Text("correction.date", bundle: .module) }
                .environment(\.calendar, CivilDraft.calendar).environment(\.timeZone, TimeZone(secondsFromGMT: 0)!)
                .accessibilityIdentifier(id + ".date")
            Picker(selection: hour) {
                ForEach(0..<24, id: \.self) { Text(String(format: "%02d", $0)).tag($0) }
            } label: { Text("correction.hour", bundle: .module) }.accessibilityIdentifier(id + ".hour")
            Picker(selection: minute) {
                ForEach(0..<60, id: \.self) { Text(String(format: "%02d", $0)).tag($0) }
            } label: { Text("correction.minute", bundle: .module) }.accessibilityIdentifier(id + ".minute")
            Text(String(format: String(localized: "correction.precision", bundle: .module), draft.second, draft.millisecond))
                .accessibilityLabel(Text(verbatim: String(format: String(localized: "correction.precision_accessibility", bundle: .module, locale: locale), spokenUnit(draft.second, .seconds, locale: locale), spokenUnit(draft.millisecond, .milliseconds, locale: locale))))
                .accessibilityIdentifier(id + ".precision")
            if let available {
                if available.candidates.isEmpty { Text("correction.no_occurrence", bundle: .module).accessibilityIdentifier(id + ".unavailable") }
                else {
                    Text(available.candidates.count > 1 ? "correction.ambiguous" : "correction.choose_offset", bundle: .module)
                    Picker(selection: selected) {
                        Text("correction.choose", bundle: .module).tag(Int?.none)
                        ForEach(available.candidates, id: \.utcOffsetSeconds) { candidate in
                            Text(verbatim: offsetText(candidate.utcOffsetSeconds)).accessibilityLabel(Text(verbatim: offsetAccessibility(candidate.utcOffsetSeconds, locale: locale))).tag(Optional(candidate.utcOffsetSeconds))
                        }
                    } label: { Text("correction.offset", bundle: .module) }
                        .accessibilityIdentifier(id + ".offset")
                    if let offset = selected.wrappedValue { Text(verbatim: offsetText(offset)).accessibilityLabel(Text(verbatim: offsetAccessibility(offset, locale: locale))).accessibilityIdentifier(id + ".selected_offset") }
                }
            } else if failed && completedRequest == request { Text("correction.unavailable", bundle: .module) }
            else { Text("correction.resolving", bundle: .module) }
        }
        .task(id: request) {
            choice = nil; resolution = nil; completedRequest = nil; failed = false
            guard let current = request else { return }
            do {
                try await Task.sleep(for: .milliseconds(250))
                let value = try await resolver(current.civil, current.zone)
                guard !Task.isCancelled, request == current,
                      value.civilTime == current.civil, value.timeZoneIdentifier == current.zone else { return }
                resolution = value; completedRequest = current
            } catch {
                guard !Task.isCancelled, request == current else { return }
                completedRequest = current; failed = true
            }
        }
    }
}
