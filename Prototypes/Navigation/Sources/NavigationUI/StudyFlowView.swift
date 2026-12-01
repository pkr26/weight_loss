import NavigationState
import Observation
import StudyPersistence
import SwiftUI

/// Fixed, synthetic interaction previews. No plan, health record or service is implemented.
@MainActor
struct StudyFlowView: View {
    @Bindable var session: StudySession
    @State private var proposedDay: StudyDay = .november16

    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            Text("More synthetic study tasks").font(.headline)
            Text("Fixed examples only. No plan, fast, reminder, health record or server connection is created. UI receipt storage is labeled separately.").font(.caption)
            DisclosureGroup { adaptation } label: {
                Text("A disrupted sample week").accessibilityIdentifier("study.disruption")
            }
            DisclosureGroup { comeback } label: {
                Text("Return or continue a sample break").accessibilityIdentifier("study.comeback")
            }
            DisclosureGroup { experience } label: {
                Text("Choose a sample experience").accessibilityIdentifier("study.experience")
            }
            DisclosureGroup { dataStatus } label: {
                Text("Understand sample data status").accessibilityIdentifier("study.dataStatus")
            }
            Text(session.flow.outcome.studyCopy).accessibilityIdentifier("study.flowOutcome")
        }
    }

    private var adaptation: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("A check-in example, not fasting guidance").font(.headline)
            Text("Sample clock: \(session.flow.sampleDay.label)")
            Text("Review an illustrative check-in card after a declared disruption. No duration, target or physiological estimate is proposed.")
            Button("Travel example") { session.flow.beginDisruption(.travel) }
            Button("Shift example") { session.flow.beginDisruption(.shift) }
            Button("Busy-week example") { session.flow.beginDisruption(.busyWeek) }
            if let window = session.flow.declaredWindow {
                Text("Declared study window: \(window.startDay.label) to \(window.endDay.label), \(window.explicitTimeZone). Source: your explicit sample selection.")
            }
            Picker("Sample future effective day", selection: $proposedDay) {
                ForEach(StudyDay.allCases, id: \.self) { Text($0.label).tag($0) }
            }
            Button("Create a check-in preview") {
                session.flow.proposeAdaptation(routine: .laterCheckIn, effectiveDay: proposedDay)
            }
            .accessibilityIdentifier("study.adaptation.propose")
            if let proposal = session.flow.proposal {
                Text("Before: \(proposal.before.studyTitle)")
                Text("After: \(proposal.after.studyTitle)")
                Text("Effective: \(proposal.effectiveDay.label). Earlier example cards stay unchanged.")
                Text("Review before: \(proposal.reviewBeforeDay.label). Changed circumstances or expiry prevent silent acceptance.")
                Text("Preview: \(session.flow.proposalState.studyTitle)")
                    .accessibilityIdentifier("study.adaptation.state")
                if session.flow.editDraft != nil {
                    Picker("Edit sample check-in", selection: Binding(
                        get: { session.flow.editDraft?.routine ?? .usualCheckIn },
                        set: { routine in
                            if let current = session.flow.editDraft {
                                session.flow.updateEdit(routine: routine, effectiveDay: current.effectiveDay)
                            }
                        }
                    )) {
                        ForEach(StudyRoutine.allCases, id: \.self) { Text($0.studyTitle).tag($0) }
                    }
                    Picker("Edit sample effective day", selection: Binding(
                        get: { session.flow.editDraft?.effectiveDay ?? .november16 },
                        set: { day in
                            if let current = session.flow.editDraft {
                                session.flow.updateEdit(routine: current.routine, effectiveDay: day)
                            }
                        }
                    )) {
                        ForEach(StudyDay.allCases, id: \.self) { Text($0.label).tag($0) }
                    }
                    Button("Keep edited preview") { session.flow.saveEdit() }
                    Button("Cancel preview edit") { session.flow.cancelEdit() }
                } else {
                    Button("Accept this sample preview") { session.flow.acceptProposal(proposal.id) }
                        .accessibilityIdentifier("study.adaptation.accept")
                    Button("Edit sample preview") { session.flow.startEditingProposal() }
                    Button("Decline sample preview") { session.flow.declineProposal(proposal.id) }
                        .accessibilityIdentifier("study.adaptation.decline")
                }
            }
            if let accepted = session.flow.acceptedPreview {
                Text("Accepted example retained: \(accepted.after.studyTitle), effective \(accepted.effectiveDay.label).")
                if session.flow.acceptedPreviewNeedsReview {
                    Text("Circumstances changed. The accepted example is retained and marked for review; no history or real plan is rewritten.")
                }
            }
            Button("Advance sample clock to Nov 16") { session.flow.advanceSampleDay(to: .november16) }
            Button("Advance sample clock to Nov 18 · review expires") { session.flow.advanceSampleDay(to: .november18) }
            Text("Choose another disruption to test stale previews. Backward sample-clock changes are rejected. A new sample identity restarts these fixed examples.")
                .font(.caption)
            ForEach(StudySurface.allCases, id: \.self) { surface in
                Text("\(surface.studyTitle): \(session.flow.projection(for: surface).routine.studyTitle)")
            }
        }.padding(.vertical, 8)
    }

    private var comeback: some View {
        VStack(alignment: .leading, spacing: 12) {
            if session.flow.returnChoice == .offered {
                Text("A return is optional").font(.headline)
                Text("Choose one small action or continue a break. There are no lost points, required backfills or compensatory targets.")
                Button("Choose one small sample step") { session.chooseReturnForSession(.oneSmallStep) }
                Button("Continue the sample break") { session.chooseReturnForSession(.continuedBreak) }
                    .accessibilityIdentifier("study.comeback.break")
                Button("Dismiss sample return card on this device") { session.dismissReturnOnDevice() }
                    .disabled(!session.receipt.canDismissOnDevice)
                    .accessibilityIdentifier("study.receipt.dismiss")
                Button("Dismiss for this session only") { session.chooseReturnForSession(.dismissed) }
            } else {
                Text(session.flow.returnChoice.studyTitle)
                Text("This choice reaches every study preview in memory. Only an explicitly saved dismissal receipt can restore after relaunch; other sample choices are temporary.")
                if session.flow.returnChoice == .oneSmallStep {
                    Button("Try the existing sample food draft") { session.send(.food) }
                }
                Button("Voluntarily choose one small step instead") { session.chooseReturnForSession(.oneSmallStep) }
                Button("Keep a sample break") { session.chooseReturnForSession(.continuedBreak) }
            }
            Text(session.receipt.status.studyCopy).accessibilityIdentifier("study.receipt.status")
            if let dismissed = session.receipt.confirmedDismissal {
                Text(dismissed ? "Confirmed UI receipt: return card dismissed." : "Confirmed UI receipt: dismissal reset.")
            }
            Text("The stored receipt contains only a version, random study generation and dismissal flag. Food/Meds drafts, history, preferences, links and health text stay out of it.").font(.caption)
            Button("Reload UI receipt to verify storage") { session.loadReceipt() }
            Button("Stop waiting for receipt IO") { session.cancelReceiptWait() }
            Button("Review new sample identity and receipt reset", role: .destructive) { session.requestIdentityClear() }
                .accessibilityIdentifier("study.identity.reviewFromReturn")
            ForEach(StudySurface.allCases, id: \.self) { surface in
                Text("\(surface.studyTitle): return card \(session.flow.projection(for: surface).returnPromptVisible ? "offered" : "not repeated")")
            }
        }.padding(.vertical, 8)
    }

    private var experience: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("Elective preferences are separate from eligibility").font(.headline)
            Text(session.flow.activeSampleCardVisible ? "Illustrative active-fast card retained. Sample End remains available." : "Sample End was reached; no actual fast or history record was changed.")
            Picker("Sample experience", selection: Binding(
                get: { session.flow.experience },
                set: { session.chooseExperience($0, detail: session.flow.detail) }
            )) {
                ForEach(StudyExperience.allCases, id: \.self) { Text($0.studyTitle).tag($0) }
            }
            .accessibilityIdentifier("study.experience.choice")
            Picker("Sample detail", selection: Binding(
                get: { session.flow.detail },
                set: { session.chooseExperience(session.flow.experience, detail: $0) }
            )) {
                ForEach(StudyDetail.allCases, id: \.self) { Text($0.rawValue.capitalized).tag($0) }
            }
            if let review = session.flow.experienceReview {
                Text("Review \(review.experience.studyTitle) with \(review.detail.rawValue) detail").font(.headline)
                Text(review.retainsSampleCard ? "An illustrative active-fast card is present. Changing a preference does not end it." : "The End navigation task remains available.")
                if review.retainsDrafts {
                    Text("Retained study drafts stay intact. This preference does not save or discard them.")
                }
                Button("Keep sample card and drafts; change preference") { session.flow.resolveExperience(keepSampleAndDrafts: true) }
                    .accessibilityIdentifier("study.experience.confirm")
                Button("Cancel preference change") { session.flow.resolveExperience(keepSampleAndDrafts: false) }
                    .accessibilityIdentifier("study.experience.cancel")
                Button("Go directly to sample End instead") { session.send(.syntheticEnd) }
            }
            DisclosureGroup("Research-only availability fixture") {
                Picker("Synthetic availability · never clinical clearance", selection: Binding(
                    get: { session.flow.eligibilityFixture },
                    set: { session.flow.setEligibilityFixture($0) }
                )) {
                    Text("Unknown").tag(StudyEligibilityFixture.unknown)
                    Text("Unavailable").tag(StudyEligibilityFixture.unavailable)
                    Text("Illustrative available fixture").tag(StudyEligibilityFixture.illustrativeAvailable)
                }
            }
            Text(session.flow.projection(for: .today).fastingPromptVisible ? "Illustrative fasting prompt visible in this selected demo fixture." : "Sample fasting prompts are unavailable or suppressed.")
            Text(session.flow.projection(for: .today).optionalWeightPromptVisible ? "Optional detailed sample weight prompt visible; no weight value exists." : "Optional sample weight prompts hidden.")
            Text("Food, habits and history remain available as study routes. No actual goal, calorie target or medical decision is made.")
            Button("Open existing sample food draft") { session.send(.food) }
            Button("Open Me history route") { session.send(.open(.history)) }
            ForEach(session.flow.illustrativeHistoryCards, id: \.self) { Text($0).font(.caption) }
        }.padding(.vertical, 8)
    }

    private var dataStatus: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("Select an illustration, not an actual operation").font(.headline)
            Picker("Status example", selection: Binding(
                get: { session.flow.dataExample },
                set: { session.flow.selectDataExample($0) }
            )) {
                ForEach(StudyDataExample.allCases, id: \.self) { Text($0.studyTitle).tag($0) }
            }
            .accessibilityIdentifier("study.status.choice")
            Text(session.flow.dataExample.studyExplanation).accessibilityIdentifier("study.status.explanation")
            if let success = session.flow.dataExample.exampleLastSourceSuccess,
               let attempt = session.flow.dataExample.exampleLastSourceAttempt
            {
                Text("Example last success: \(success.label). Example latest attempt: \(attempt.label). A later attempt is not a later success.")
            }
            Button("Explain this example's recovery route") { session.flow.explainRecovery() }
            if session.flow.outcome == .recoveryExplanation {
                Text(session.flow.dataExample.recovery.studyExplanation)
                    .accessibilityIdentifier("study.status.recovery")
            }
            Text("No retry, upload, grant, export or restore runs. This button cannot turn a queued example into a server acknowledgment.").font(.caption)
        }.padding(.vertical, 8)
    }
}

private extension StudyRoutine {
    var studyTitle: String {
        switch self {
        case .usualCheckIn: "Usual sample check-in"
        case .laterCheckIn: "Later sample check-in"
        case .simplerCheckIn: "Simpler sample check-in"
        }
    }
}

private extension StudySurface {
    var studyTitle: String {
        switch self {
        case .today: "Today preview"
        case .reminderPreview: "Reminder preview · nothing scheduled"
        case .coachPreview: "Coach preview · no model or advice"
        }
    }
}

private extension StudyProposalState {
    var studyTitle: String {
        switch self {
        case .absent: "No preview"
        case .reviewRequired: "Ready for your review"
        case .accepted: "Accepted for this study only"
        case .declined: "Declined; no change applied"
        case .stale: "Circumstances changed; make a fresh preview"
        case .expired: "Review window expired; start a new sample identity"
        }
    }
}

private extension StudyReturnChoice {
    var studyTitle: String {
        switch self {
        case .offered: "Optional return card"
        case .oneSmallStep: "One small sample action chosen"
        case .continuedBreak: "Continue a sample break; restrictive prompts stay hidden"
        case .dismissed: "Return card dismissed for this study identity"
        }
    }
}

private extension StudyExperience {
    var studyTitle: String {
        switch self {
        case .fasting: "Fasting preference"
        case .nonFasting: "Non-fasting preference"
        case .maintenance: "Maintenance preference · no calculated prescription"
        }
    }
}

private extension StudyDataExample {
    var studyTitle: String {
        self == .knownZero ? "Explicit known zero" : rawValue.capitalized
    }

    var studyExplanation: String {
        switch self {
        case .draft: "Example: unsaved draft, not a committed local record or server acknowledgment."
        case .local: "Example: committed on this device only, with no remote request. This prototype has no health-record store or sync; UI receipt storage is labeled separately."
        case .pending: "Example: committed locally and queued. Queued does not mean acknowledged by a server."
        case .acknowledged: "Example: a server acknowledgment would be known here. This is selected sample data; no server connection exists."
        case .conflict: "Example: accepted data and a candidate need review. Recovery must not silently overwrite them or grant a new purpose."
        case .stale: "Example: source evidence is old. Last attempt and success differ; an unknown current value is not zero."
        case .missing: "Example: no value recorded. Missing is not measured zero or proof of denied permission."
        case .knownZero: "Example: an explicitly recorded synthetic count of 0, distinct from missing data."
        case .unavailable: "Example: source result unavailable. Value and permission conclusion remain unknown; manual routes remain possible."
        case .exportReceipt: "Example: an export receipt records a generation/share event and selected scope. It cannot guarantee destination retention, usable backup or restoration. No export runs here."
        }
    }
}

private extension StudyReceiptStatus {
    var studyCopy: String {
        switch self {
        case .notLoaded: "UI receipt has not been checked. Dismissal is unknown."
        case .loading: "Checking the UI receipt. Navigation and sample End remain available."
        case .missing: "No UI receipt was found. This is not a confirmed saved dismissal or reset."
        case .restored: "A UI receipt was read from this device. Other sample choices were not restored."
        case .saving: "Saving dismissal receipt; storage is not confirmed yet."
        case .saved: "UI dismissal receipt write confirmed on this device. No health record was saved or uploaded."
        case .resetting: "Sample memory cleared. Stored receipt reset is pending and unconfirmed."
        case .resetConfirmed: "Stored UI receipt reset confirmed. Sample drafts and other choices were never in it."
        case .corrupt: "UI receipt is malformed. Dismissal is unknown; explicit reset can replace this study-only receipt."
        case .futureVersion: "UI receipt version is unsupported. Dismissal is unknown; no automatic migration or reset occurred."
        case .unavailable: "UI receipt storage is unavailable or unconfirmed. Reload or explicitly retry the study-only reset."
        case .stale: "Storage changed during this choice. Nothing is confirmed; reload before trying again."
        case .cancelledUnknown: "Stopped waiting. A write may already have completed; reload to verify. No rollback or durable reset is claimed."
        }
    }
}

private extension StudyRecovery {
    var studyExplanation: String {
        switch self {
        case .draft: "A draft can be reopened in the study editor and kept for this session or explicitly discarded. It is not a saved health record."
        case .queue: "A real queued record would need delivery status and an authorized retry route. Opening this explanation does not deliver it or manufacture acknowledgment."
        case .conflict: "A real conflict needs a review of the retained value and candidate before any replacement. This example cannot silently choose either value."
        case .manualRoute: "An unavailable source does not prevent the manual-food study route. Permission and source availability need separate checks in a real integration; missing data cannot answer those questions."
        case .exportScope: "Review an actual receipt's included scope and verify the destination separately. A receipt alone cannot establish a usable backup or an available restoration route."
        case .none: "This example has no pending recovery action. A local record and a server acknowledgment describe different facts; neither promises backup or device restoration."
        }
    }
}

private extension StudyFlowOutcome {
    var studyCopy: String {
        switch self {
        case .idle: "Synthetic flow examples only. No health record has been committed or sent."
        case .applied: "Sample flow updated. UI receipt storage status is shown separately; no health record changed."
        case .reviewRequired: "Review the sample change before choosing."
        case .cancelled: "Cancelled. The prior choice remains."
        case .recoveryExplanation: "Recovery explanation only; no record, permission, delivery or export changed."
        case let .rejected(reason):
            switch reason {
            case .futureDayRequired: "Choose a future sample effective day."
            case .expired, .fixtureWindowEnded: "The fixed study window ended. Start a new sample identity to repeat it."
            case .stale, .unknownPreview: "That preview is outdated or unavailable. Review a fresh sample."
            case .noDisruption: "Choose a sample disruption first."
            case .finishEditing: "Keep or cancel the sample edit first."
            case .notReviewable: "There is no pending choice to apply."
            case .pendingDecision: "Resolve the existing sample preference decision first."
            case .identityChanged: "The sample identity changed; old choices cannot apply."
            case .backwardClock: "The sample clock cannot move backward."
            }
        }
    }
}
