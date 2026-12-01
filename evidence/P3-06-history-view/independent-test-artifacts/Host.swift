import DomainTypes
import FastingDomain
import FastingHistoryFeature
import FastingCorrectionFeature
import SwiftUI
actor Gate {
    var waiting: [CheckedContinuation<Void, Never>] = []
    func wait() async { await withCheckedContinuation { waiting.append($0) } }
    func release() { let pending = waiting; waiting = []; pending.forEach { $0.resume() } }
}
let confirmationGate = Gate()
@main struct IndependentHost: App { var body: some Scene { WindowGroup { ProbeHost() } } }
private struct ProbeHost: View {
    let args = ProcessInfo.processInfo.arguments
    @State private var proposals = 0
    @State private var selected = "none"
    @State private var endTarget = "none"
    @State private var changed = false
    @State private var warning = false
    @State private var confirmationEntered = false
    private let base: Int64 = 1705340096789
    private var workspace: WorkspaceID { WorkspaceID(rawValue: UUID(uuidString: changed && args.contains("--change-workspace") ? "33456789-abcd-4efa-8bcd-23456789abcd" : "23456789-abcd-4efa-8bcd-23456789abcd")!)! }
    private func id(_ first: String) -> RecordID { RecordID(rawValue: UUID(uuidString: first + "-abcd-4efa-8bcd-23456789abcd")!)! }
    private func active(_ first: String, _ at: Int64) -> FastingSession { try! FastingSession.start(id: id(first), workspaceID: workspace, at: Instant(millisecondsSince1970: at)!, observed: Instant(millisecondsSince1970: at)!) }
    private func completed(_ first: String, _ at: Int64) -> FastingSession { try! active(first, at).ending(at: Instant(millisecondsSince1970: at + 3_600_000)!, observed: Instant(millisecondsSince1970: at + 3_600_000)!) }
    private var history: FastingSessionHistory {
        if args.contains("--empty") { return try! FastingSessionHistory(workspaceID: workspace, sessions: []) }
        let a = completed("11111111", base), b = completed("22222222", base + 7_200_000)
        let c = active(changed && args.contains("--change-active") ? "44444444" : "33333333", base + 14_400_000)
        let mid = changed && args.contains("--change-selected") ? (try! active("22222222", base + 7_200_000).ending(at: Instant(millisecondsSince1970: base + 10_800_001)!, observed: Instant(millisecondsSince1970: base + 10_800_001)!)) : b
        let items: [FastingSession] = changed && args.contains("--remove-selected") ? [a,c] : [mid,a,c]
        return try! FastingSessionHistory(workspaceID: workspace, sessions: items)
    }
    var body: some View {
        VStack(spacing: 0) {
            VStack(spacing: 2) {
                Text("proposals=\(proposals) selected=\(selected) end=\(endTarget) entered=\(confirmationEntered)").accessibilityIdentifier("probe.counts")
                HStack {
                    Button("Change") { changed = true }.accessibilityIdentifier("probe.change")
                    Button("Revert") { changed = false }.accessibilityIdentifier("probe.revert")
                    Button("Warning") { warning.toggle() }.accessibilityIdentifier("probe.warning")
                    Button("Release") { Task { await confirmationGate.release() } }.accessibilityIdentifier("probe.release")
                }
            }.font(.caption2).environment(\.dynamicTypeSize, .large)
            FastingHistoryView(history: history, revision: changed && args.contains("--change-revision") ? 2 : 1,
                observed: Instant(millisecondsSince1970: base + (changed && args.contains("--change-observed") ? 21_000_000 : 20_000_000))!,
                timeZoneIdentifier: changed && args.contains("--change-zone") ? "UTC" : "America/New_York",
                clockState: warning ? .reviewRequired(.backwardClockChange) : .monitoring,
                resolveForTesting: { civil, zone in try LocalCivilTimeResolver.resolve(civil, timeZoneIdentifier: zone) },
                beforeConfirmationForTesting: { if args.contains("--hold-confirm") { await MainActor.run { confirmationEntered = true }; await confirmationGate.wait() } },
                onPropose: { intent in proposals += 1; selected = intent.correction.expected.id == id("22222222") ? "B" : (intent.correction.expected.id == id("11111111") ? "A" : "C") },
                onEndFast: { record in endTarget = record == id("33333333") ? "C" : (record == id("44444444") ? "D" : "other") })
        }.preferredColorScheme(args.contains("--dark") ? .dark : .light)
            .environment(\.dynamicTypeSize, args.contains("--large") ? .accessibility5 : .large)
            .environment(\.locale, Locale(identifier: args.contains("--thai") ? "th_TH" : "en_US"))
    }
}
