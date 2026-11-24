import Foundation

/// Fixed presentation fixtures, not production dates, targets or a scheduling algorithm.
public enum StudyDay: Int, CaseIterable, Comparable, Hashable, Sendable {
    case november14, november15, november16, november17, november18, november19

    public static func < (lhs: Self, rhs: Self) -> Bool {
        lhs.rawValue < rhs.rawValue
    }

    public var label: String {
        "Nov \(rawValue + 14), 2026 · sample day"
    }
}

public enum StudyRoutine: String, CaseIterable, Hashable, Sendable {
    case usualCheckIn, laterCheckIn, simplerCheckIn
}

public enum StudyDisruption: String, CaseIterable, Hashable, Sendable { case travel, shift, busyWeek }

public struct StudyDisruptionWindow: Equatable, Sendable {
    public let kind: StudyDisruption
    public let startDay: StudyDay
    public let endDay: StudyDay
    public let explicitTimeZone: String
}

public enum StudyExperience: String, CaseIterable, Hashable, Sendable { case fasting, nonFasting, maintenance }
public enum StudyDetail: String, CaseIterable, Hashable, Sendable { case simple, detailed }
public enum StudyEligibilityFixture: Hashable, Sendable { case unknown, unavailable, illustrativeAvailable }
public enum StudyReturnChoice: Sendable { case offered, oneSmallStep, continuedBreak, dismissed }
public enum StudyProposalDecision: Sendable { case reviewRequired, accepted, declined }
public enum StudyProposalState: Sendable { case absent, reviewRequired, accepted, declined, stale, expired }
public enum StudySurface: String, CaseIterable, Hashable, Sendable { case today, reminderPreview, coachPreview }

public struct StudyPreviewID: Equatable, Sendable {
    public let studyIdentity: Int
    public let ordinal: Int
}

public struct StudyAdaptationPreview: Equatable, Sendable {
    public let id: StudyPreviewID
    public let studyRevision: Int
    public let before: StudyRoutine
    public let after: StudyRoutine
    public let effectiveDay: StudyDay
    public let reviewBeforeDay: StudyDay
    public fileprivate(set) var decision: StudyProposalDecision
}

public struct StudyAdaptationEdit: Equatable, Sendable {
    public let previewID: StudyPreviewID
    public fileprivate(set) var routine: StudyRoutine
    public fileprivate(set) var effectiveDay: StudyDay
}

public struct StudyExperienceReview: Equatable, Sendable {
    public let experience: StudyExperience
    public let detail: StudyDetail
    public let retainsSampleCard: Bool
    public let retainsDrafts: Bool
}

public enum StudyFlowFailure: Equatable, Sendable {
    case noDisruption, futureDayRequired, expired, stale, notReviewable, finishEditing
    case unknownPreview, pendingDecision, identityChanged, backwardClock, fixtureWindowEnded
}

public enum StudyFlowOutcome: Equatable, Sendable {
    case idle, applied, reviewRequired, cancelled, recoveryExplanation
    case rejected(StudyFlowFailure)
}

public enum StudySampleValue: Equatable, Sendable {
    case missing, knownCount(Int), unavailable, notApplicable
}

public enum StudyLocalTruth: Sendable { case draft, committed, notObserved }
public enum StudyRemoteTruth: Sendable { case notRequested, queued, acknowledged, conflicted, unknown }
public enum StudyRecovery: Sendable { case draft, queue, conflict, manualRoute, exportScope, none }

/// These are deliberately selected examples, never observations of an actual store or service.
public enum StudyDataExample: String, CaseIterable, Hashable, Sendable {
    case draft, local, pending, acknowledged, conflict, stale, missing, knownZero, unavailable, exportReceipt

    public var localTruth: StudyLocalTruth {
        switch self {
        case .draft: .draft
        case .local, .pending, .acknowledged, .conflict: .committed
        default: .notObserved
        }
    }

    public var remoteTruth: StudyRemoteTruth {
        switch self {
        case .pending: .queued
        case .acknowledged: .acknowledged
        case .conflict: .conflicted
        case .local, .draft: .notRequested
        default: .unknown
        }
    }

    public var value: StudySampleValue {
        switch self {
        case .knownZero: .knownCount(0)
        case .missing, .stale: .missing
        case .unavailable: .unavailable
        default: .notApplicable
        }
    }

    public var recovery: StudyRecovery {
        switch self {
        case .draft: .draft
        case .pending: .queue
        case .conflict: .conflict
        case .missing, .stale, .unavailable: .manualRoute
        case .exportReceipt: .exportScope
        default: .none
        }
    }

    public var provesPermissionDenied: Bool {
        false
    }

    public var guaranteesBackupOrRestore: Bool {
        false
    }

    public var exampleLastSourceSuccess: StudyDay? {
        self == .stale ? .november14 : nil
    }

    public var exampleLastSourceAttempt: StudyDay? {
        self == .stale ? .november16 : nil
    }
}

public struct StudySurfaceProjection: Equatable, Sendable {
    public let routine: StudyRoutine
    public let proposalState: StudyProposalState
    public let returnPromptVisible: Bool
    public let fastingPromptVisible: Bool
    public let optionalWeightPromptVisible: Bool
    public let acceptedPreviewNeedsReview: Bool
}

/// In-memory interaction-study choices only. This is not shared_context or any product domain.
public struct StudyFlowState: Equatable, Sendable {
    public let studyIdentity: Int
    public let illustrativeHistoryCards = ["Earlier sample day · usual check-in", "Earlier sample day · no entry recorded"]
    public private(set) var sampleDay: StudyDay = .november14
    public private(set) var studyRevision = 0
    public private(set) var declaredWindow: StudyDisruptionWindow?
    public private(set) var proposal: StudyAdaptationPreview?
    public private(set) var acceptedPreview: StudyAdaptationPreview?
    public private(set) var editDraft: StudyAdaptationEdit?
    public private(set) var experience: StudyExperience = .fasting
    public private(set) var detail: StudyDetail = .simple
    public private(set) var eligibilityFixture: StudyEligibilityFixture = .unknown
    public private(set) var experienceReview: StudyExperienceReview?
    public private(set) var returnChoice: StudyReturnChoice = .offered
    public private(set) var activeSampleCardVisible = true
    public private(set) var dataExample: StudyDataExample = .missing
    public private(set) var outcome: StudyFlowOutcome = .idle
    private var nextPreviewOrdinal = 0

    public init(studyIdentity: Int = 0) {
        self.studyIdentity = studyIdentity
    }

    public var disruption: StudyDisruption? {
        declaredWindow?.kind
    }

    public var proposalState: StudyProposalState {
        guard let proposal else { return .absent }
        switch proposal.decision {
        case .accepted: return .accepted
        case .declined: return .declined
        case .reviewRequired:
            if sampleDay >= proposal.reviewBeforeDay {
                return .expired
            }
            if proposal.studyRevision != studyRevision {
                return .stale
            }
            return .reviewRequired
        }
    }

    public var acceptedPreviewNeedsReview: Bool {
        acceptedPreview.map { $0.studyRevision != studyRevision } ?? false
    }

    public var displayedRoutine: StudyRoutine {
        guard let acceptedPreview, sampleDay >= acceptedPreview.effectiveDay else { return .usualCheckIn }
        return acceptedPreview.after
    }

    public func projection(for _: StudySurface) -> StudySurfaceProjection {
        let fastingVisible = experience == .fasting && eligibilityFixture == .illustrativeAvailable
            && returnChoice != .continuedBreak
        return StudySurfaceProjection(
            routine: displayedRoutine, proposalState: proposalState,
            returnPromptVisible: returnChoice == .offered,
            fastingPromptVisible: fastingVisible,
            optionalWeightPromptVisible: fastingVisible && detail == .detailed,
            acceptedPreviewNeedsReview: acceptedPreviewNeedsReview
        )
    }

    @discardableResult
    public mutating func beginDisruption(_ kind: StudyDisruption) -> StudyFlowOutcome {
        guard sampleDay < .november18 else { return finish(.rejected(.fixtureWindowEnded)) }
        declaredWindow = StudyDisruptionWindow(kind: kind, startDay: sampleDay, endDay: .november18,
                                               explicitTimeZone: "America/Phoenix")
        studyRevision += 1
        return finish(.applied)
    }

    @discardableResult
    public mutating func proposeAdaptation(routine: StudyRoutine, effectiveDay: StudyDay) -> StudyFlowOutcome {
        guard editDraft == nil else { return finish(.rejected(.finishEditing)) }
        guard disruption != nil else { return finish(.rejected(.noDisruption)) }
        guard sampleDay < .november18 else { return finish(.rejected(.expired)) }
        guard effectiveDay > sampleDay else { return finish(.rejected(.futureDayRequired)) }
        proposal = makePreview(routine: routine, effectiveDay: effectiveDay)
        return finish(.reviewRequired)
    }

    @discardableResult
    public mutating func startEditingProposal() -> StudyFlowOutcome {
        guard editDraft == nil else { return finish(.rejected(.finishEditing)) }
        guard let proposal else { return finish(.rejected(.unknownPreview)) }
        guard proposalState == .reviewRequired else { return finish(.rejected(reviewFailure)) }
        editDraft = StudyAdaptationEdit(previewID: proposal.id, routine: proposal.after, effectiveDay: proposal.effectiveDay)
        return finish(.applied)
    }

    public mutating func updateEdit(routine: StudyRoutine, effectiveDay: StudyDay) {
        guard editDraft != nil else { return }
        editDraft?.routine = routine
        editDraft?.effectiveDay = effectiveDay
    }

    public mutating func cancelEdit() {
        editDraft = nil
        outcome = .cancelled
    }

    @discardableResult
    public mutating func saveEdit() -> StudyFlowOutcome {
        guard let editDraft, let proposal else { return finish(.rejected(.unknownPreview)) }
        guard editDraft.previewID == proposal.id, proposalState == .reviewRequired else {
            return finish(.rejected(reviewFailure))
        }
        guard editDraft.effectiveDay > sampleDay else { return finish(.rejected(.futureDayRequired)) }
        self.proposal = makePreview(routine: editDraft.routine, effectiveDay: editDraft.effectiveDay)
        self.editDraft = nil
        return finish(.reviewRequired)
    }

    @discardableResult
    public mutating func acceptProposal(_ id: StudyPreviewID) -> StudyFlowOutcome {
        guard editDraft == nil else { return finish(.rejected(.finishEditing)) }
        guard var proposal, proposal.id == id else { return finish(.rejected(.unknownPreview)) }
        guard proposalState == .reviewRequired else { return finish(.rejected(reviewFailure)) }
        guard proposal.effectiveDay > sampleDay else { return finish(.rejected(.futureDayRequired)) }
        proposal.decision = .accepted
        self.proposal = proposal
        acceptedPreview = proposal
        return finish(.applied)
    }

    @discardableResult
    public mutating func declineProposal(_ id: StudyPreviewID) -> StudyFlowOutcome {
        guard editDraft == nil else { return finish(.rejected(.finishEditing)) }
        guard var proposal, proposal.id == id else { return finish(.rejected(.unknownPreview)) }
        guard proposal.decision == .reviewRequired else { return finish(.rejected(.notReviewable)) }
        proposal.decision = .declined
        self.proposal = proposal
        return finish(.applied)
    }

    @discardableResult
    public mutating func advanceSampleDay(to day: StudyDay) -> StudyFlowOutcome {
        guard day >= sampleDay else { return finish(.rejected(.backwardClock)) }
        if sampleDay < .november18, day >= .november18, disruption != nil {
            studyRevision += 1
        }
        sampleDay = day
        return finish(.applied)
    }

    public mutating func chooseReturn(_ choice: StudyReturnChoice) {
        // Re-offering a dismissed card is only allowed by explicitly resetting the study identity.
        guard choice != .offered else { return }
        returnChoice = choice
        outcome = .applied
    }

    public mutating func setEligibilityFixture(_ fixture: StudyEligibilityFixture) {
        eligibilityFixture = fixture
        outcome = .applied
    }

    @discardableResult
    public mutating func requestExperience(_ experience: StudyExperience, detail: StudyDetail, hasRetainedDraft: Bool) -> StudyFlowOutcome {
        guard experienceReview == nil else { return finish(.rejected(.pendingDecision)) }
        guard self.experience != experience || self.detail != detail else { return finish(.applied) }
        if activeSampleCardVisible || hasRetainedDraft {
            experienceReview = StudyExperienceReview(experience: experience, detail: detail,
                                                     retainsSampleCard: activeSampleCardVisible, retainsDrafts: hasRetainedDraft)
            return finish(.reviewRequired)
        }
        self.experience = experience
        self.detail = detail
        return finish(.applied)
    }

    @discardableResult
    public mutating func resolveExperience(keepSampleAndDrafts: Bool) -> StudyFlowOutcome {
        guard let review = experienceReview else { return finish(.rejected(.notReviewable)) }
        experienceReview = nil
        guard keepSampleAndDrafts else { return finish(.cancelled) }
        experience = review.experience
        detail = review.detail
        return finish(.applied)
    }

    public mutating func selectDataExample(_ example: StudyDataExample) {
        dataExample = example
        outcome = .idle
    }

    public mutating func explainRecovery() {
        // An explanation is not a retry, grant, upload, acknowledgment, export or restoration.
        outcome = .recoveryExplanation
    }

    fileprivate mutating func reachedSampleEnd() {
        activeSampleCardVisible = false
        experienceReview = nil
        outcome = .applied
    }

    private var reviewFailure: StudyFlowFailure {
        switch proposalState {
        case .expired: .expired
        case .stale: .stale
        default: .notReviewable
        }
    }

    private mutating func makePreview(routine: StudyRoutine, effectiveDay: StudyDay) -> StudyAdaptationPreview {
        nextPreviewOrdinal += 1
        return StudyAdaptationPreview(id: StudyPreviewID(studyIdentity: studyIdentity, ordinal: nextPreviewOrdinal),
                                      studyRevision: studyRevision, before: displayedRoutine, after: routine,
                                      effectiveDay: effectiveDay, reviewBeforeDay: .november18, decision: .reviewRequired)
    }

    private mutating func finish(_ result: StudyFlowOutcome) -> StudyFlowOutcome {
        outcome = result
        return result
    }
}

/// The only bridge is between two synthetic in-memory study values, never product commands.
public enum StudyFlowBridge {
    @discardableResult
    public static func requestExperience(navigation: NavigationState, flow: inout StudyFlowState,
                                         experience: StudyExperience, detail: StudyDetail) -> StudyFlowOutcome
    {
        guard navigation.studyIdentity == flow.studyIdentity else { return .rejected(.identityChanged) }
        return flow.requestExperience(experience, detail: detail, hasRetainedDraft: navigation.drafts.values.contains { $0.isDirty })
    }

    public static func endSampleTask(navigation: inout NavigationState, flow: inout StudyFlowState) {
        navigation.request(.syntheticEnd)
        if navigation.studyIdentity != flow.studyIdentity {
            flow = StudyFlowState(studyIdentity: navigation.studyIdentity)
        }
        flow.reachedSampleEnd()
    }

    public static func clearIdentity(navigation: inout NavigationState, flow: inout StudyFlowState) {
        navigation.clearStudyIdentity()
        flow = StudyFlowState(studyIdentity: navigation.studyIdentity)
    }
}
