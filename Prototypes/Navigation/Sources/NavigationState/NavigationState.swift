import Foundation

public enum Destination: String, CaseIterable, Hashable, Sendable {
    case today, explore, me, meds
}

/// This is an explicitly chosen study configuration, never a source-order claim.
public struct ProvisionalLayout: Equatable, Sendable {
    public let label: String
    public let baseOrder: [Destination]
    public let medicationInsertionIndex: Int

    public enum Invalid: Error { case label, baseDestinations, insertionIndex }

    public init(label: String, baseOrder: [Destination], medicationInsertionIndex: Int) throws {
        guard !label.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { throw Invalid.label }
        guard baseOrder.count == 3, Set(baseOrder) == Set([.today, .explore, .me]) else {
            throw Invalid.baseDestinations
        }
        guard (0 ... baseOrder.count).contains(medicationInsertionIndex) else { throw Invalid.insertionIndex }
        self.label = label
        self.baseOrder = baseOrder
        self.medicationInsertionIndex = medicationInsertionIndex
    }

    public func destinations(medicationEnabled: Bool) -> [Destination] {
        var result = baseOrder
        if medicationEnabled {
            result.insert(.meds, at: medicationInsertionIndex)
        }
        return result
    }
}

public enum Route: String, Hashable, Sendable {
    case plan, foodJournal, learning, challengeCatalog, coach
    case profile, history, achievements, activeChallenges, completedChallenges, settings, medicationData
    case medicationSample

    public var owner: Destination {
        switch self {
        case .plan, .foodJournal: .today
        case .learning, .challengeCatalog, .coach: .explore
        case .profile, .history, .achievements, .activeChallenges, .completedChallenges, .settings, .medicationData: .me
        case .medicationSample: .meds
        }
    }
}

public enum FocusTarget: Hashable, Sendable {
    case root(Destination), todayEnd, todayFood, globalAdd, medicationSetting, medicationEditor, draftInput
}

public enum DraftKind: String, Hashable, Sendable { case food, medication }
public struct StudyDraft: Equatable, Sendable {
    public let token: Int
    public fileprivate(set) var text: String
    public fileprivate(set) var savedSessionText: String
    public var isDirty: Bool {
        text != savedSessionText
    }
}

public struct ReturnPoint: Equatable, Sendable {
    public let destination: Destination
    public let path: [Route]
    public let focus: FocusTarget
    public let studyIdentity: Int
}

public enum Presentation: Equatable, Sendable {
    case addChooser(ReturnPoint)
    case editor(DraftKind, ReturnPoint)
}

public enum NavigationRequest: Equatable, Sendable {
    case select(Destination), open(Route), add, food, medicationEditor, disableMedication, syntheticEnd
}

public enum DraftResolution: Sendable { case saveForSession, discard, cancel }
public enum StudyNotice: Equatable, Sendable {
    case none, hiddenMedication, savedInSession, discarded, endTaskOnly, rejectedLink, draftLimit, identityCleared
}

/// No health record, permission, durable save or plan mutation exists in this study model.
public struct NavigationState: Equatable, Sendable {
    public let layout: ProvisionalLayout
    public private(set) var selected: Destination = .today
    public private(set) var medicationEnabled = false
    public private(set) var paths: [Destination: [Route]] = Dictionary(uniqueKeysWithValues: Destination.allCases.map { ($0, []) })
    public private(set) var drafts: [DraftKind: StudyDraft] = [:]
    public private(set) var presentation: Presentation?
    public private(set) var pending: NavigationRequest?
    public private(set) var pendingDraft: DraftKind?
    public private(set) var focus: FocusTarget = .todayEnd
    public private(set) var notice: StudyNotice = .none
    public private(set) var studyIdentity = 0
    private var nextDraftToken = 0

    public init(layout: ProvisionalLayout) {
        self.layout = layout
    }

    public var destinations: [Destination] {
        layout.destinations(medicationEnabled: medicationEnabled)
    }

    public func path(for destination: Destination) -> [Route] {
        paths[destination, default: []]
    }

    public var editingKind: DraftKind? {
        if case let .editor(kind, _) = presentation {
            return kind
        }
        return nil
    }

    public mutating func request(_ request: NavigationRequest) {
        // The sample End task is always reachable and retains any editor draft.
        if request == .syntheticEnd {
            pending = nil
            pendingDraft = nil
            keepDraftAndClose()
            perform(request)
            return
        }
        guard pending == nil else { return }
        let dirtyKind: DraftKind? = if request == .disableMedication {
            editingKind.flatMap { drafts[$0]?.isDirty == true ? $0 : nil }
                ?? (drafts[.medication]?.isDirty == true ? .medication : nil)
        } else {
            editingKind.flatMap { drafts[$0]?.isDirty == true ? $0 : nil }
        }
        if let dirtyKind {
            pending = request
            pendingDraft = dirtyKind
            return
        }
        keepDraftAndClose()
        perform(request)
    }

    /// Called only by explicit local Settings controls. Link parsing has no equivalent action.
    public mutating func setMedicationModeFromSettings(_ enabled: Bool) {
        guard pending == nil else { return }
        if enabled {
            medicationEnabled = true
            focus = .medicationSetting
            notice = .none
        } else {
            request(.disableMedication)
        }
    }

    public mutating func updateDraft(_ text: String) {
        guard pending == nil, let kind = editingKind else { return }
        guard text.count <= 2000 else { notice = .draftLimit; return }
        drafts[kind]?.text = text
        focus = .draftInput
    }

    public mutating func chooseFoodFromAdd() {
        guard pending == nil, case let .addChooser(origin) = presentation else { return }
        beginEditor(.food, origin: origin)
    }

    public mutating func keepDraftAndClose() {
        guard pending == nil, let current = presentation else { return }
        let origin: ReturnPoint = switch current {
        case let .addChooser(point), let .editor(_, point): point
        }
        presentation = nil
        restore(origin)
    }

    public mutating func saveEditorForSession() {
        guard pending == nil, let kind = editingKind else { return }
        save(kind)
        keepDraftAndClose()
        notice = .savedInSession
    }

    public mutating func discardEditor() {
        guard pending == nil, let kind = editingKind else { return }
        discard(kind)
        keepDraftAndClose()
        notice = .discarded
    }

    public mutating func resolve(_ resolution: DraftResolution) {
        guard let request = pending, let kind = pendingDraft else { return }
        pending = nil
        pendingDraft = nil
        switch resolution {
        case .cancel:
            focus = editingKind == nil ? visibleFocus(for: selected) : .draftInput
            return
        case .saveForSession: save(kind)
        case .discard: discard(kind)
        }
        keepDraftAndClose()
        self.request(request)
    }

    /// NavigationStack can only shorten its current path through native Back gestures.
    public mutating func popPath(to candidate: [Route], in destination: Destination) {
        guard pending == nil, presentation == nil, destination == selected,
              candidate.count <= path(for: destination).count,
              Array(path(for: destination).prefix(candidate.count)) == candidate else { return }
        paths[destination] = candidate
        focus = visibleFocus(for: destination)
    }

    public mutating func receivePrototypeLink(_ text: String) {
        guard let request = PrototypeLink.parse(text) else { notice = .rejectedLink; return }
        self.request(request)
    }

    /// Synthetic identity switch: no auth, account transition or deletion implementation.
    public mutating func clearStudyIdentity() {
        studyIdentity += 1
        paths = Dictionary(uniqueKeysWithValues: Destination.allCases.map { ($0, []) })
        drafts = [:]
        presentation = nil
        pending = nil
        pendingDraft = nil
        medicationEnabled = false
        selected = .today
        focus = .todayEnd
        notice = .identityCleared
    }

    private mutating func save(_ kind: DraftKind) {
        guard let text = drafts[kind]?.text else { return }
        drafts[kind]?.savedSessionText = text
    }

    private mutating func discard(_ kind: DraftKind) {
        guard let draft = drafts[kind] else { return }
        if draft.savedSessionText.isEmpty {
            drafts[kind] = nil
        } else {
            drafts[kind]?.text = draft.savedSessionText
        }
    }

    private func origin(focus: FocusTarget) -> ReturnPoint {
        ReturnPoint(destination: selected, path: path(for: selected), focus: focus, studyIdentity: studyIdentity)
    }

    private func visibleFocus(for destination: Destination) -> FocusTarget {
        if let route = path(for: destination).last {
            return route == .settings ? .medicationSetting : .globalAdd
        }
        return destination == .today ? .todayEnd : .root(destination)
    }

    private mutating func restore(_ origin: ReturnPoint) {
        guard origin.studyIdentity == studyIdentity else { return }
        let destination: Destination = origin.destination == .meds && !medicationEnabled ? .today : origin.destination
        selected = destination
        paths[destination] = destination == origin.destination ? origin.path : []
        focus = destination == origin.destination ? origin.focus : .todayEnd
    }

    private mutating func beginEditor(_ kind: DraftKind, origin: ReturnPoint) {
        if drafts[kind] == nil {
            nextDraftToken += 1
            drafts[kind] = StudyDraft(token: nextDraftToken, text: "", savedSessionText: "")
        }
        presentation = .editor(kind, origin)
        focus = .draftInput
        notice = .none
    }

    private mutating func perform(_ request: NavigationRequest) {
        notice = .none
        switch request {
        case let .select(destination):
            if destination == .meds, !medicationEnabled {
                showHiddenMedicationSettings(); return
            }
            selected = destination
            focus = visibleFocus(for: destination)
        case let .open(route):
            if route.owner == .meds, !medicationEnabled {
                showHiddenMedicationSettings(); return
            }
            selected = route.owner
            switch route {
            case .activeChallenges: paths[.me] = [.profile, .activeChallenges]
            case .completedChallenges: paths[.me] = [.achievements, .completedChallenges]
            case .medicationData: paths[.me] = [.profile, .settings, .medicationData]
            default: paths[route.owner, default: []].append(route)
            }
            focus = route == .settings ? .medicationSetting : .globalAdd
        case .add:
            presentation = .addChooser(origin(focus: .globalAdd))
            focus = .globalAdd
        case .food:
            beginEditor(.food, origin: origin(focus: selected == .today && path(for: .today).isEmpty ? .todayFood : .globalAdd))
        case .medicationEditor:
            guard medicationEnabled else { showHiddenMedicationSettings(); return }
            selected = .meds
            beginEditor(.medication, origin: origin(focus: path(for: .meds).isEmpty ? .medicationEditor : .globalAdd))
        case .disableMedication:
            medicationEnabled = false
            paths[.meds] = []
            if selected == .meds {
                selected = .today
            }
            focus = visibleFocus(for: selected)
        case .syntheticEnd:
            selected = .today
            paths[.today] = []
            focus = .todayEnd
            notice = .endTaskOnly
        }
    }

    private mutating func showHiddenMedicationSettings() {
        selected = .me
        paths[.me] = [.profile, .settings]
        focus = .medicationSetting
        notice = .hiddenMedication
    }
}

/// Unregistered study-only URL text. No app scheme, record ID, query or mutation is accepted.
public enum PrototypeLink {
    public static func parse(_ text: String) -> NavigationRequest? {
        guard let components = URLComponents(string: text),
              components.scheme == "prototype-nav", components.host == "open",
              components.user == nil, components.password == nil, components.port == nil,
              components.query == nil, components.fragment == nil,
              components.percentEncodedPath == components.path else { return nil }
        switch components.path {
        case "/today": return .select(.today)
        case "/explore": return .select(.explore)
        case "/me": return .select(.me)
        case "/meds": return .select(.meds)
        case "/food": return .food
        case "/history": return .open(.history)
        case "/achievements": return .open(.achievements)
        case "/challenge-catalog": return .open(.challengeCatalog)
        case "/active-challenges": return .open(.activeChallenges)
        case "/completed-challenges": return .open(.completedChallenges)
        case "/settings": return .open(.settings)
        default: return nil
        }
    }
}
