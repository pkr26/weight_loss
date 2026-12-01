import DomainTypes
import FastingDomain
import FastingCorrectionFeature
import SwiftUI

actor Gate {
    var waiting: [CheckedContinuation<Void, Never>] = []
    var claimed = false
    func claimFirst() -> Bool { if claimed { return false }; claimed = true; return true }
    func wait() async { await withCheckedContinuation { waiting.append($0) } }
    func release() { let pending = waiting; waiting = []; pending.forEach { $0.resume() } }
}
let confirmationGate = Gate()
let resolutionGate = Gate()
@main struct IndependentHost: App { var body: some Scene { WindowGroup { ProbeHost() } } }
private struct ProbeHost: View {
    let args = ProcessInfo.processInfo.arguments
    @State private var callbacks = 0
    @State private var cancels = 0
    @State private var ends = 0
    @State private var changed = false
    @State private var warning = false
    @State private var present = true
    @State private var confirmationEntered = false
    @State private var resolutionEntered = false
    private var scenario: String { args.first(where: { $0.hasPrefix("--scenario=") }).map { String($0.dropFirst(11)) } ?? "active" }
    private var zone: String { changed && args.contains("--change-zone") ? "UTC" : (scenario == "historical" ? "Africa/Monrovia" : (scenario == "lord" ? "Australia/Lord_Howe" : "America/New_York")) }
    private var start: Int64 {
        switch scenario {
        case "fold": return 1730611800789
        case "historical": return -2208943011013
        case "gap": return 1710052200789
        case "lord": return 1712414700789
        default: return 1705340096789
        }
    }
    private var identity: WorkspaceID { WorkspaceID(rawValue: UUID(uuidString: "23456789-abcd-4efa-8bcd-23456789abcd")!)! }
    private var original: FastingSession {
        let base = try! FastingSession.start(id: RecordID(rawValue: UUID(uuidString: "33456789-abcd-4efa-8bcd-23456789abcd")!)!, workspaceID: identity, at: Instant(millisecondsSince1970: start)!, observed: Instant(millisecondsSince1970: start)!)
        if ["completed", "completed-active"].contains(scenario) { return try! base.ending(at: Instant(millisecondsSince1970: start + 7200000)!, observed: Instant(millisecondsSince1970: start + 7200000)!) }
        return base
    }
    private var expected: FastingSession {
        if changed && args.contains("--change-expected") { return try! original.withTarget(3600) }
        return original
    }
    private var history: FastingSessionHistory {
        let item = changed && args.contains("--change-history") ? (try! original.withTarget(3600)) : original
        if scenario == "overlap" {
            let prior = try! FastingSession.start(id: RecordID(rawValue: UUID(uuidString: "53456789-abcd-4efa-8bcd-23456789abcd")!)!, workspaceID: identity, at: Instant(millisecondsSince1970: start - 7_200_000)!, observed: Instant(millisecondsSince1970: start - 7_200_000)!)
            let finished = try! prior.ending(at: Instant(millisecondsSince1970: start - 1_800_000)!, observed: Instant(millisecondsSince1970: start - 1_800_000)!)
            return try! FastingSessionHistory(workspaceID: identity, sessions: [finished, item])
        }
        if scenario == "completed-active" {
            let running = try! FastingSession.start(id: RecordID(rawValue: UUID(uuidString: "43456789-abcd-4efa-8bcd-23456789abcd")!)!, workspaceID: identity, at: Instant(millisecondsSince1970: start + 7_500_000)!, observed: Instant(millisecondsSince1970: start + 7_500_000)!)
            return try! FastingSessionHistory(workspaceID: identity, sessions: [item, running])
        }
        return try! FastingSessionHistory(workspaceID: identity, sessions: [item])
    }
    var body: some View {
        VStack(spacing: 0) {
            VStack(spacing: 2) {
                Text("confirm=\(callbacks) cancel=\(cancels) end=\(ends) entered=\(confirmationEntered) resolving=\(resolutionEntered)").accessibilityIdentifier("probe.counts")
                HStack {
                    Button("Change") { changed = true }.accessibilityIdentifier("probe.change")
                    Button("Revert") { changed = false }.accessibilityIdentifier("probe.revert")
                    Button("Warning") { warning.toggle() }.accessibilityIdentifier("probe.warning")
                    Button("Dismiss") { present = false }.accessibilityIdentifier("probe.dismiss")
                    Button("Release") { Task { await confirmationGate.release(); await resolutionGate.release() } }.accessibilityIdentifier("probe.release")
                }
            }.font(.caption2).environment(\.dynamicTypeSize, .large)
            if present {
                FastingHistoryCorrectionView(history: history, expected: expected, observed: Instant(millisecondsSince1970: start + (scenario == "future" ? -1_000 : (changed && args.contains("--change-observed") ? 10_000_000 : 9_000_000)))!, timeZoneIdentifier: zone,
                    clockState: warning ? .reviewRequired(.backwardClockChange) : .monitoring, revision: changed && args.contains("--change-revision") ? 2 : 1,
                    resolveForTesting: { civil, zone in
                        if args.contains("--hold-resolve"), await resolutionGate.claimFirst() { await MainActor.run { resolutionEntered = true }; await resolutionGate.wait() }
                        return try LocalCivilTimeResolver.resolve(civil, timeZoneIdentifier: zone)
                    }, beforeConfirmationForTesting: { if args.contains("--hold-confirm") { await MainActor.run { confirmationEntered = true }; await confirmationGate.wait() } },
                    onConfirm: { _ in callbacks += 1 }, onCancel: { cancels += 1 }, onEndFast: { ends += 1 })
            }
        }.preferredColorScheme(args.contains("--dark") ? .dark : .light)
            .environment(\.dynamicTypeSize, args.contains("--large") ? .accessibility5 : .large)
    }
}
