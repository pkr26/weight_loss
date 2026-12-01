import Foundation
import NavigationState
import Observation
import StudyPersistence
import SwiftUI

@MainActor
@Observable
final class StudySession {
    var state: NavigationState
    var flow: StudyFlowState
    var receipt = StudyReceiptPresentation()
    var identityClearReview = false
    @ObservationIgnored private let receiptStore: any StudyReceiptStorage
    @ObservationIgnored private var receiptTask: Task<Void, Never>?

    init(layout: ProvisionalLayout, receiptStore: any StudyReceiptStorage = StudyReceiptStore(
        url: URL.applicationSupportDirectory.appendingPathComponent("NavigationStudyOnly", isDirectory: true)
            .appendingPathComponent("return-card-receipt.json")
    )) {
        state = NavigationState(layout: layout)
        flow = StudyFlowState()
        self.receiptStore = receiptStore
    }

    func send(_ request: NavigationRequest) {
        if request == .syntheticEnd {
            identityClearReview = false
            StudyFlowBridge.endSampleTask(navigation: &state, flow: &flow)
        } else {
            state.request(request)
        }
    }

    func chooseExperience(_ experience: StudyExperience, detail: StudyDetail) {
        StudyFlowBridge.requestExperience(navigation: state, flow: &flow, experience: experience, detail: detail)
    }

    func requestIdentityClear() {
        identityClearReview = true
    }

    func cancelIdentityClear() {
        identityClearReview = false
    }

    func confirmIdentityClear() {
        identityClearReview = false
        receiptTask?.cancel()
        StudyFlowBridge.clearIdentity(navigation: &state, flow: &flow)
        let operation = receipt.beginReset(studyIdentity: state.studyIdentity)
        receiptTask = Task { [weak self, receiptStore] in
            let read = await receiptStore.read()
            guard let self, let pending = receipt.prepareReset(read, for: operation) else { return }
            let result = await receiptStore.write(pending.command)
            applyReceipt(receipt.completeWrite(result, for: operation))
        }
    }

    func loadReceipt() {
        receiptTask?.cancel()
        let operation = receipt.beginLoad()
        receiptTask = Task { [weak self, receiptStore] in
            let result = await receiptStore.read()
            guard let self else { return }
            applyReceipt(receipt.completeLoad(result, for: operation))
        }
    }

    func dismissReturnOnDevice() {
        guard let pending = receipt.beginDismissal() else { return }
        receiptTask?.cancel()
        receiptTask = Task { [weak self, receiptStore] in
            let result = await receiptStore.write(pending.command)
            guard let self else { return }
            applyReceipt(receipt.completeWrite(result, for: pending.operation))
        }
    }

    func chooseReturnForSession(_ choice: StudyReturnChoice) {
        receiptTask?.cancel()
        receipt.protectNewEphemeralChoice()
        flow.chooseReturn(choice)
    }

    func cancelReceiptWait() {
        receiptTask?.cancel()
        receiptTask = nil
        receipt.cancelWaiting()
    }

    private func applyReceipt(_ effect: StudyReceiptEffect) {
        guard effect != .ignored else { return }
        receiptTask = nil
        if effect == .dismissReturn {
            flow.chooseReturn(.dismissed)
        }
    }
}

/// Native study UI only. Only a synthetic UI dismissal receipt has a durable store.
@MainActor
public struct NavigationStudyView: View {
    @State private var session: StudySession?
    @State private var layoutError: String?
    @State private var pendingLaunchLink: URL?

    public init() {}

    public var body: some View {
        content
            .onOpenURL { url in
                if let session {
                    guard !session.identityClearReview else { return }
                    session.state.receivePrototypeLink(url.absoluteString)
                } else {
                    pendingLaunchLink = url
                }
            }
    }

    @ViewBuilder private var content: some View {
        if let session {
            StudyTabs(session: session)
        } else {
            ScrollView {
                VStack(alignment: .leading, spacing: 20) {
                    Text("Navigation study").font(.largeTitle.bold())
                    Text("Synthetic interaction prototype. No health data is recorded.")
                    if pendingLaunchLink != nil {
                        Text("Choose a layout to open the study link.")
                            .accessibilityIdentifier("layout.pendingLink")
                    }
                    Text("Current source-backed tab order is unknown. Choose an explicitly provisional layout for this review; neither choice freezes the app's order.")
                    Button("Review layout A: Today, Explore, Me; optional Meds last") {
                        choose(label: "Provisional A · order not verified", order: [.today, .explore, .me], insertion: 3)
                    }
                    .accessibilityIdentifier("layout.provisionalA")
                    Button("Review layout B: Explore, Today, Me; optional Meds after Today") {
                        choose(label: "Provisional B · order not verified", order: [.explore, .today, .me], insertion: 2)
                    }
                    .accessibilityIdentifier("layout.provisionalB")
                    if let layoutError {
                        Text(layoutError).foregroundStyle(.red)
                    }
                }
                .buttonStyle(.bordered)
                .tint(.primary)
                .padding()
            }
        }
    }

    private func choose(label: String, order: [Destination], insertion: Int) {
        do {
            let study = try StudySession(layout: ProvisionalLayout(label: label, baseOrder: order, medicationInsertionIndex: insertion))
            if let pendingLaunchLink {
                study.state.receivePrototypeLink(pendingLaunchLink.absoluteString)
                self.pendingLaunchLink = nil
            }
            session = study
            study.loadReceipt()
        } catch {
            layoutError = "The study layout is invalid. Choose another review configuration."
        }
    }
}

@MainActor
private struct StudyTabs: View {
    @Bindable var session: StudySession
    @Environment(\.colorScheme) private var colorScheme
    @Environment(\.dynamicTypeSize) private var dynamicTypeSize
    @AccessibilityFocusState private var focused: FocusTarget?
    @FocusState private var linkFocused: Bool
    @State private var linkText = "prototype-nav://open/history"
#if DEBUG && targetEnvironment(simulator)
    @State private var rootFocusRequests: [String]? = ProcessInfo.processInfo.environment[
        "NAVIGATION_STUDY_TEST_ROOT_FOCUS"
    ].map { _ in [] }
#endif

    var body: some View {
        VStack(spacing: 0) {
            ViewThatFits(in: .horizontal) {
                Text("Synthetic study · no health data or guidance")
                Text("Synthetic study")
                    .accessibilityLabel("Synthetic study · no health data or guidance")
            }
            .font(.caption.bold())
            .padding(8)
            .frame(maxWidth: .infinity)
            .background(.yellow.opacity(0.18))
            .accessibilityIdentifier("study.banner")
            layoutCaption
            TabView(selection: Binding(get: { session.state.selected }, set: { session.send(.select($0)) })) {
                ForEach(session.state.destinations, id: \.self) { destination in
                    NavigationStack(path: Binding(
                        get: { session.state.path(for: destination) },
                        set: { session.state.popPath(to: $0, in: destination) }
                    )) {
                        root(destination)
                            .navigationDestination(for: Route.self) { route in routeDetail(route) }
                            .navigationTitle(destination.title)
                            .navigationBarTitleDisplayMode(destination == .today && dynamicTypeSize.isAccessibilitySize ? .inline : .automatic)
                            .toolbar {
                                ToolbarItem(placement: .primaryAction) {
                                    Button("Add", systemImage: "plus") { session.send(.add) }
                                        .accessibilityIdentifier("global.add")
                                        .accessibilityFocused($focused, equals: .globalAdd)
                                }
                            }
                    }
                    .tabItem { Label(destination.title, systemImage: destination.symbol) }
                    .tag(destination)
                }
            }
            .tint(.primary)
        }
        .sheet(isPresented: Binding(get: { session.state.presentation != nil }, set: {
            if !$0 {
                session.state.keepDraftAndClose()
            }
        }), onDismiss: restoreRootFocus) {
            StudySheet(session: session)
                .interactiveDismissDisabled()
        }
        .confirmationDialog("Review synthetic identity clear", isPresented: Binding(
            get: { session.identityClearReview },
            set: {
                if !$0 {
                    session.cancelIdentityClear()
                }
            }
        ), titleVisibility: .visible) {
            Button("Confirm clear sample memory and reset UI receipt", role: .destructive) { session.confirmIdentityClear() }
                .accessibilityIdentifier("study.identity.confirm")
            Button("Cancel; keep sample state") { session.cancelIdentityClear() }
                .accessibilityIdentifier("study.identity.cancel")
            Button("End sample task instead") { session.send(.syntheticEnd) }
                .accessibilityIdentifier("study.identity.end")
        } message: {
            Text("Clears only synthetic draft/tab/mode/temporary choices. The UI receipt reset remains pending until its write is confirmed. This is not account sign-out, health-history erasure or a domain reset. Cancel keeps sample state; End preserves drafts without resetting identity.")
        }
        .modifier(DraftResolutionPrompt(session: session, inSheet: false))
        .onChange(of: session.state.focus) { _, _ in restoreRootFocus() }
        .onChange(of: session.state.presentation != nil) { _, presented in
            if presented { requestRootFocus(nil) }
        }
        .onChange(of: session.state.pending != nil || session.identityClearReview) { _, reviewing in
            if reviewing { requestRootFocus(nil) } else { restoreRootFocus() }
        }
        .onChange(of: session.state.studyIdentity) { _, _ in linkText = "prototype-nav://open/history" }
    }

    private func root(_ destination: Destination) -> some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 18) {
                Text(destination.title).font(.title2.bold())
                    .accessibilityFocused($focused, equals: .root(destination))
                switch destination {
                case .today:
                    if !dynamicTypeSize.isAccessibilitySize {
                        sampleEndButton
                    }
                    notice
                    Text("No fast is running. The End task only demonstrates access to the control; it does not end or save a record.")
                    Button("Log sample food") { session.send(.food) }
                        .accessibilityIdentifier("today.food")
                        .accessibilityFocused($focused, equals: .todayFood)
                    Button("Plan route · unavailable guidance") { session.send(.open(.plan)) }
                case .explore:
                    Button("Learning route") { session.send(.open(.learning)) }
                    Button("Discover sample challenges") { session.send(.open(.challengeCatalog)) }
                    Button("Coach route · unavailable") { session.send(.open(.coach)) }
                case .me:
                    Button("Profile") { session.send(.open(.profile)) }
                    Button("History route") { session.send(.open(.history)) }
                    Button("Achievements route") { session.send(.open(.achievements)) }
                    Button("Active sample challenges") { session.send(.open(.activeChallenges)) }
                    Button("Completed sample challenges") { session.send(.open(.completedChallenges)) }
                    Button("Settings") { session.send(.open(.settings)) }
                        .accessibilityIdentifier("me.settings")
                case .meds:
                    Text("Optional Meds navigation sample. No medication instructions, dose, symptom, reminder or estimate is available.")
                    Button("Open synthetic Meds editor") { session.send(.medicationEditor) }
                        .accessibilityIdentifier("meds.editor")
                        .accessibilityFocused($focused, equals: .medicationEditor)
                    DisclosureGroup("Settings · optional Meds mode") { MedicationSetting(session: session) }
                }
                if destination != .today {
                    notice
                }
                if let draft = session.state.drafts[.food] {
                    Text(draft.isDirty ? "Food study draft retained in this process." : "Food study draft saved for this session only.")
                        .font(.caption)
                }
                Divider()
                StudyFlowView(session: session).id(session.state.studyIdentity)
                Divider()
                Text("Study link input").font(.headline)
                TextField("Prototype link", text: $linkText)
                    .textFieldStyle(.roundedBorder)
                    .focused($linkFocused)
                    .submitLabel(.go)
                    .onSubmit(submitStudyLink)
                    .accessibilityIdentifier("study.linkInput")
                Button("Clear study link") { linkText = "" }
                    .accessibilityIdentifier("study.clearLink")
                Button("Open allowlisted study route", action: submitStudyLink)
                    .accessibilityIdentifier("study.openLink")
                Button("Switch sample identity · review clear and UI receipt reset", role: .destructive) { session.requestIdentityClear() }
                    .accessibilityIdentifier("study.clearIdentity")
            }
            .buttonStyle(.bordered)
            .tint(.primary)
            .padding()
        }
        .safeAreaInset(edge: .top, spacing: 0) {
            if destination == .today && dynamicTypeSize.isAccessibilitySize {
                sampleEndButton
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .padding(.horizontal)
                    .padding(.vertical, 8)
                    .background(.background)
            }
        }
    }

    private var sampleEndButton: some View {
        Button(role: .destructive) {
            session.send(.syntheticEnd)
        } label: {
            Text("End sample fast").fixedSize(horizontal: false, vertical: true)
                .frame(minWidth: 44, minHeight: 44)
        }
        .buttonStyle(.borderedProminent)
        .buttonBorderShape(.roundedRectangle(radius: 16))
        .tint(Color(red: 191.0 / 255, green: 31.0 / 255, blue: 51.0 / 255))
        .accessibilityIdentifier("today.endSample")
        .accessibilityFocused($focused, equals: .todayEnd)
    }

    private var layoutAccessibilityIdentifier: String {
        var identifier = "study.layout"
        if dynamicTypeSize == .accessibility5 { identifier += ".accessibility5" }
        if colorScheme == .dark { identifier += ".dark" }
        return identifier
    }

    @ViewBuilder private var layoutCaption: some View {
        let caption = Text(session.state.layout.label)
            .font(.caption)
            .padding(.horizontal)
            .accessibilityIdentifier(layoutAccessibilityIdentifier)
#if DEBUG && targetEnvironment(simulator)
        if let rootFocusRequests {
            caption.accessibilityValue(rootFocusRequests.joined(separator: " | "))
        } else {
            caption
        }
#else
        caption
#endif
    }

    private func routeDetail(_ route: Route) -> some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 18) {
                Text(route.title).font(.title2.bold())
                switch route {
                case .settings:
                    MedicationSetting(session: session, accessibilityFocus: $focused)
                    Button("Private medication-data route") { session.send(.open(.medicationData)) }
                case .profile:
                    Button("Settings") { session.send(.open(.settings)) }
                    Button("Active sample challenges") { session.send(.open(.activeChallenges)) }
                case .achievements:
                    Button("Completed sample challenges") { session.send(.open(.completedChallenges)) }
                case .challengeCatalog:
                    Text("Discovery belongs in Explore. This study does not join any challenge.")
                    Button("Inspect active sample in Me") { session.send(.open(.activeChallenges)) }
                case .activeChallenges:
                    Text("Original synthetic attempt: STUDY-ATTEMPT-A")
                        .accessibilityIdentifier("study.challenge.attempt")
                    Text("Explore and Me open this same study-only item. No progress, count, reward, join, social share or challenge record exists.")
                case .learning:
                    StudyUnavailableLearning(session: session)
                case .medicationData:
                    Text("Private Settings route remains available with mode off. This prototype contains no medication history.")
                default:
                    Text("Navigation destination only. Records, learning content, charts and personalized guidance are unavailable in this study.")
                }
                Button("Return to Today / End task") { session.send(.syntheticEnd) }
                notice
            }
            .buttonStyle(.bordered)
            .tint(.primary)
            .padding()
        }
        .navigationTitle(route.title)
    }

    private var notice: some View {
        Text(session.state.notice.copy)
            .font(.callout)
            .accessibilityIdentifier("study.notice")
    }

    private func submitStudyLink() {
        linkFocused = false
        session.state.receivePrototypeLink(linkText)
    }

    private func restoreRootFocus() {
        guard session.state.presentation == nil, session.state.pending == nil,
              !session.identityClearReview else { return }
        requestRootFocus(session.state.focus)
    }

    private func requestRootFocus(_ target: FocusTarget?) {
        focused = target
#if DEBUG && targetEnvironment(simulator)
        if let rootFocusRequests {
            let surface = session.state.presentation.map { _ in "sheet" } ?? "tabs"
            let phase = session.state.pending.map { _ in "\(surface) review" } ?? surface
            let request = target.map { String(describing: $0) } ?? "released"
            self.rootFocusRequests = Array((rootFocusRequests + ["\(phase): \(request)"]).suffix(16))
        }
#endif
    }
}

@MainActor
private struct StudyUnavailableLearning: View {
    @Bindable var session: StudySession
    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            Text("Original synthetic availability examples").font(.headline)
            Text("Study version: NAV16-v1 · not a clinical/content policy")
                .accessibilityIdentifier("study.content.version")
            Text("Review date: unknown · Approver: none")
                .accessibilityIdentifier("study.content.review")
            Text("Unreviewed sample · unavailable")
                .accessibilityIdentifier("study.content.unreviewed")
            Text("No qualified review was supplied. This card contains no lesson, media or health advice and cannot be presented as reviewed guidance.")
            Text("Retired sample · unavailable")
                .accessibilityIdentifier("study.content.retired")
            Text("Retired is a selected synthetic status. No prior publication or approval history is asserted; the sample stays unavailable rather than substituting old guidance.")
            Text("Personalized estimates and medication models: no approved model supplied; unavailable. A sample experience choice cannot grant eligibility.")
                .accessibilityIdentifier("study.content.modelUnavailable")
            Button("Open manual food study draft") { session.send(.food) }
                .accessibilityIdentifier("study.content.manual")
            Button("End sample task from unavailable learning") { session.send(.syntheticEnd) }
                .accessibilityIdentifier("study.content.end")
        }
    }
}

@MainActor
private struct MedicationSetting: View {
    @Bindable var session: StudySession
    var accessibilityFocus: AccessibilityFocusState<FocusTarget?>.Binding?

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("Settings · local study preference").font(.headline)
            if let accessibilityFocus {
                modeToggle.accessibilityFocused(accessibilityFocus, equals: .medicationSetting)
            } else {
                modeToggle
            }
            Text("An explicit setting controls this tab. Links and sample identity changes cannot enable it. No consent, reminder or clinical clearance is granted.")
                .font(.caption)
        }
    }

    private var modeToggle: some View {
        Toggle("Enable optional Meds tab", isOn: Binding(
            get: { session.state.medicationEnabled },
            set: { session.state.setMedicationModeFromSettings($0) }
        ))
        .accessibilityIdentifier("settings.medsMode")
    }
}

@MainActor
private struct StudySheet: View {
    @Bindable var session: StudySession
    @FocusState private var inputFocused: Bool
    @AccessibilityFocusState private var accessibilityInputFocused: Bool

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 18) {
                    if case .addChooser = session.state.presentation {
                        Text("Global Add · synthetic logging choices").font(.title2)
                        Button("Food study draft") { session.state.chooseFoodFromAdd() }
                            .accessibilityIdentifier("add.food")
                        Button("Cancel") { session.state.keepDraftAndClose() }
                    } else if let kind = session.state.editingKind {
                        Text(kind == .food ? "Synthetic food draft" : "Synthetic Meds draft").font(.title2)
                        Text("Write sample text only. This editor never creates a food or medication record.")
                        VStack(alignment: .leading, spacing: 6) {
                            Text("Draft text")
                                .font(.subheadline.weight(.semibold))
                                .accessibilityIdentifier("editor.textLabel")
                            TextField("", text: Binding(
                                get: { session.state.drafts[kind]?.text ?? "" },
                                set: { session.state.updateDraft($0) }
                            ), axis: .vertical)
                                .textFieldStyle(.roundedBorder)
                                .focused($inputFocused)
                                .accessibilityFocused($accessibilityInputFocused)
                                .accessibilityLabel("Synthetic draft text")
                                .accessibilityIdentifier("editor.text")
                        }
                        Button("Keep draft and return to tabs") { session.state.keepDraftAndClose() }
                            .accessibilityIdentifier("editor.keep")
                        Button("Save for study session only") { session.state.saveEditorForSession() }
                            .accessibilityIdentifier("editor.saveSession")
                        Button("Discard unsaved changes", role: .destructive) { session.state.discardEditor() }
                        if kind == .medication {
                            DisclosureGroup {
                                MedicationSetting(session: session)
                            } label: {
                                Text("Settings · optional Meds mode")
                                    .accessibilityIdentifier("editor.modeSettings")
                            }
                        }
                    }
                    Text(session.state.notice.copy).accessibilityIdentifier("sheet.notice")
                }
                .buttonStyle(.bordered)
                .tint(.primary)
                .padding()
            }
            .scrollDismissesKeyboard(.immediately)
            .navigationTitle("Synthetic editor")
            .toolbar {
                ToolbarItem(placement: .primaryAction) {
                    Button("End sample task") { session.send(.syntheticEnd) }
                        .accessibilityIdentifier("editor.endSample")
                }
            }
        }
        .modifier(DraftResolutionPrompt(session: session, inSheet: true))
        .onChange(of: session.state.editingKind != nil && session.state.pending == nil, initial: true) { _, editing in
            inputFocused = editing
            accessibilityInputFocused = editing
        }
    }
}

@MainActor
private struct DraftResolutionPrompt: ViewModifier {
    @Bindable var session: StudySession
    let inSheet: Bool
    func body(content: Content) -> some View {
        content.alert(session.state.pendingDraft == .medication ? "Resolve synthetic Meds draft" : "Resolve synthetic food draft", isPresented: Binding(
            get: { session.state.pending != nil && (session.state.presentation != nil) == inSheet },
            set: { _ in }
        )) {
            Button("Save for study session only") { session.state.resolve(.saveForSession) }
            Button("Discard changes", role: .destructive) { session.state.resolve(.discard) }
            Button("End sample task · retain draft") { session.send(.syntheticEnd) }
            Button("Cancel", role: .cancel) { session.state.resolve(.cancel) }
        } message: {
            Text(session.state.pendingDraft == .medication
                ? "Choose what happens to the retained synthetic Meds draft before mode removal. Nothing is saved to a health record or disk."
                : "Choose what happens to the synthetic food draft before navigation or mode removal. Nothing is saved to a health record or disk.")
        }
    }
}

private extension Destination {
    var title: String {
        rawValue.capitalized
    }

    var symbol: String {
        switch self {
        case .today: "sun.max"
        case .explore: "sparkle.magnifyingglass"
        case .me: "person.crop.circle"
        case .meds: "list.bullet.clipboard"
        }
    }
}

private extension Route {
    var title: String {
        switch self {
        case .plan: "Plan"
        case .foodJournal: "Food journal"
        case .learning: "Learning"
        case .challengeCatalog: "Challenge discovery"
        case .coach: "Coach unavailable"
        case .profile: "Profile"
        case .history: "History"
        case .achievements: "Achievements"
        case .activeChallenges: "Active sample challenges"
        case .completedChallenges: "Completed sample challenges"
        case .settings: "Settings"
        case .medicationData: "Private medication data"
        case .medicationSample: "Meds sample"
        }
    }
}

private extension StudyNotice {
    var copy: String {
        switch self {
        case .none: "Synthetic interaction state only. No records or services are implemented."
        case .hiddenMedication: "Meds is hidden. Only the explicit local Settings control can enable it."
        case .savedInSession: "Study draft saved in memory for this session only."
        case .discarded: "Unsaved study changes discarded."
        case .endTaskOnly: "End task reached. No fast exists or was changed; this is navigation research only."
        case .rejectedLink: "Unsupported study link. No action was performed."
        case .draftLimit: "Study draft limit reached. Previous text is retained."
        case .identityCleared: "Sample identity switched. Private study routes and drafts cleared."
        }
    }
}
