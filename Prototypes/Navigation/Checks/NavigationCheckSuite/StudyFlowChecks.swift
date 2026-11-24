import NavigationState

extension NavigationCheckSuite {
    private func makeStudyNavigation() throws -> NavigationState {
        try requireExpectedNavigationState(label: "Synthetic provisional flow review")
    }

    func testCleanAcceptedPreviewExpiryRequiresReviewExactlyOnce() throws {
        for start in [StudyDay.november14, .november17] {
            var flow = StudyFlowState()
            flow.advanceSampleDay(to: start)
            flow.beginDisruption(.travel)
            flow.proposeAdaptation(routine: .laterCheckIn, effectiveDay: .november19)
            try flow.acceptProposal(requireExpectedModelValue(flow.proposal?.id))
            let accepted = flow.acceptedPreview
            let history = flow.illustrativeHistoryCards
            let beforeExpiry = flow.studyRevision
            expect(!flow.acceptedPreviewNeedsReview)
            flow.advanceSampleDay(to: start)
            flow.advanceSampleDay(to: .november17)
            expect(flow.studyRevision == beforeExpiry && !flow.acceptedPreviewNeedsReview)
            flow.advanceSampleDay(to: .november18)
            expect(flow.studyRevision == beforeExpiry + 1 && flow.acceptedPreviewNeedsReview)
            flow.advanceSampleDay(to: .november18)
            flow.advanceSampleDay(to: .november19)
            flow.advanceSampleDay(to: .november19)
            expect(flow.studyRevision == beforeExpiry + 1)
            expect(flow.acceptedPreview == accepted && flow.illustrativeHistoryCards == history)
            expect(flow.displayedRoutine == .laterCheckIn)
        }
        var undisrupted = StudyFlowState()
        for day in [StudyDay.november17, .november18, .november18, .november19, .november19] {
            undisrupted.advanceSampleDay(to: day)
            expect(undisrupted.studyRevision == 0 && !undisrupted.acceptedPreviewNeedsReview)
        }
        expect(undisrupted.disruption == nil && undisrupted.proposal == nil && undisrupted.acceptedPreview == nil)
    }

    func testReselectingExperienceWithActiveCardAndDraftNeedsNoReview() throws {
        var navigation = try makeStudyNavigation()
        var flow = StudyFlowState()
        navigation.request(.food)
        navigation.updateDraft("synthetic unchanged experience draft")
        navigation.keepDraftAndClose()
        let snapshot = navigation
        let history = flow.illustrativeHistoryCards
        for _ in 0 ..< 2 {
            expect(StudyFlowBridge.requestExperience(navigation: navigation, flow: &flow, experience: .fasting, detail: .simple) == .applied)
            expect(flow.experienceReview == nil && flow.activeSampleCardVisible)
            expect(navigation == snapshot && flow.illustrativeHistoryCards == history)
        }
        expect(StudyFlowBridge.requestExperience(navigation: navigation, flow: &flow, experience: .fasting, detail: .detailed) == .reviewRequired)
        expect(flow.experienceReview?.detail == .detailed && flow.detail == .simple)
        flow.resolveExperience(keepSampleAndDrafts: false)
        expect(flow.detail == .simple && flow.experienceReview == nil && flow.activeSampleCardVisible)
        expect(navigation == snapshot)
        StudyFlowBridge.requestExperience(navigation: navigation, flow: &flow, experience: .fasting, detail: .detailed)
        flow.resolveExperience(keepSampleAndDrafts: true)
        expect(StudyFlowBridge.requestExperience(navigation: navigation, flow: &flow, experience: .fasting, detail: .detailed) == .applied)
        expect(flow.detail == .detailed && flow.experienceReview == nil && flow.activeSampleCardVisible)
        expect(navigation == snapshot && flow.illustrativeHistoryCards == history)
        expect(flow.eligibilityFixture == .unknown && !flow.projection(for: .today).fastingPromptVisible)
    }

    func testStudyDefaultsDoNotInventAvailabilityOrRecords() {
        let flow = StudyFlowState()
        expect(flow.studyIdentity == 0)
        expect(flow.sampleDay == .november14)
        expect(flow.proposal == nil && flow.acceptedPreview == nil && flow.editDraft == nil)
        expect(flow.proposalState == .absent && flow.displayedRoutine == .usualCheckIn)
        expect(flow.eligibilityFixture == .unknown && flow.experienceReview == nil)
        expect(flow.dataExample == .missing && flow.dataExample.value == .missing)
        expect(flow.illustrativeHistoryCards.count == 2)
        for surface in StudySurface.allCases {
            let projection = flow.projection(for: surface)
            expect(projection.returnPromptVisible)
            expect(!projection.fastingPromptVisible && !projection.optionalWeightPromptVisible)
            expect(!projection.acceptedPreviewNeedsReview && projection == flow.projection(for: .today))
        }
    }

    func testAdaptationRequiresDeclaredDisruptionAndFutureReview() throws {
        var flow = StudyFlowState()
        let history = flow.illustrativeHistoryCards
        expect(flow.proposeAdaptation(routine: .laterCheckIn, effectiveDay: .november16) == .rejected(.noDisruption))
        expect(flow.startEditingProposal() == .rejected(.unknownPreview))
        expect(flow.saveEdit() == .rejected(.unknownPreview))
        expect(flow.beginDisruption(.travel) == .applied)
        expect(flow.disruption == .travel)
        expect(flow.declaredWindow?.startDay == .november14 && flow.declaredWindow?.endDay == .november18)
        expect(flow.declaredWindow?.explicitTimeZone == "America/Phoenix")
        expect(flow.proposeAdaptation(routine: .laterCheckIn, effectiveDay: .november14) == .rejected(.futureDayRequired))
        expect(flow.proposal == nil && flow.acceptedPreview == nil)
        expect(flow.proposeAdaptation(routine: .laterCheckIn, effectiveDay: .november16) == .reviewRequired)
        let preview = try requireExpectedModelValue(flow.proposal)
        expect(preview.before == .usualCheckIn && preview.after == .laterCheckIn)
        expect(preview.effectiveDay == .november16 && preview.reviewBeforeDay == .november18)
        expect(preview.id.studyIdentity == flow.studyIdentity && preview.id.ordinal > 0)
        expect(preview.decision == .reviewRequired && flow.proposalState == .reviewRequired)
        expect(flow.acceptedPreview == nil && flow.displayedRoutine == .usualCheckIn)
        expect(flow.illustrativeHistoryCards == history)
        expect(flow.advanceSampleDay(to: .november15) == .applied)
        expect(flow.proposeAdaptation(routine: .simplerCheckIn, effectiveDay: .november14) == .rejected(.futureDayRequired))
        expect(flow.proposal == preview)
        expect(flow.advanceSampleDay(to: .november14) == .rejected(.backwardClock))
        expect(flow.sampleDay == .november15 && flow.proposal == preview)
    }

    func testAdaptationEditCancelAndInvalidSavePreserveReviewedChoice() throws {
        var flow = StudyFlowState()
        flow.beginDisruption(.shift)
        flow.proposeAdaptation(routine: .laterCheckIn, effectiveDay: .november16)
        let original = try requireExpectedModelValue(flow.proposal)
        expect(flow.startEditingProposal() == .applied)
        flow.updateEdit(routine: .simplerCheckIn, effectiveDay: .november17)
        let unsaved = flow.editDraft
        expect(flow.startEditingProposal() == .rejected(.finishEditing))
        expect(flow.editDraft == unsaved, "Repeated edit must not erase unsaved changes")
        expect(flow.proposeAdaptation(routine: .usualCheckIn, effectiveDay: .november15) == .rejected(.finishEditing))
        expect(flow.acceptProposal(original.id) == .rejected(.finishEditing))
        expect(flow.declineProposal(original.id) == .rejected(.finishEditing))
        flow.cancelEdit()
        expect(flow.outcome == .cancelled && flow.editDraft == nil)
        expect(flow.proposal == original && flow.acceptedPreview == nil)
        flow.startEditingProposal()
        flow.updateEdit(routine: .simplerCheckIn, effectiveDay: .november14)
        expect(flow.saveEdit() == .rejected(.futureDayRequired))
        expect(flow.editDraft?.effectiveDay == .november14 && flow.proposal == original)
        flow.updateEdit(routine: .simplerCheckIn, effectiveDay: .november17)
        expect(flow.saveEdit() == .reviewRequired)
        let edited = try requireExpectedModelValue(flow.proposal)
        expect(edited.id != original.id && edited.after == .simplerCheckIn && edited.effectiveDay == .november17)
        expect(flow.editDraft == nil && flow.displayedRoutine == .usualCheckIn)
        expect(flow.acceptProposal(original.id) == .rejected(.unknownPreview))
        expect(flow.acceptedPreview == nil && flow.proposal == edited)
        expect(flow.acceptProposal(edited.id) == .applied)
        expect(flow.acceptedPreview?.after == .simplerCheckIn)
        flow.updateEdit(routine: .usualCheckIn, effectiveDay: .november14)
        expect(flow.editDraft == nil)
    }

    func testAdaptationAcceptanceAppliesOnlyAtFutureDay() throws {
        var flow = StudyFlowState()
        flow.beginDisruption(.busyWeek)
        flow.proposeAdaptation(routine: .laterCheckIn, effectiveDay: .november17)
        let id = try requireExpectedModelValue(flow.proposal?.id)
        let history = flow.illustrativeHistoryCards
        expect(flow.acceptProposal(id) == .applied)
        expect(flow.proposal?.decision == .accepted && flow.proposalState == .accepted)
        expect(flow.displayedRoutine == .usualCheckIn)
        flow.advanceSampleDay(to: .november16)
        expect(flow.displayedRoutine == .usualCheckIn)
        flow.advanceSampleDay(to: .november17)
        for surface in StudySurface.allCases {
            expect(flow.projection(for: surface).routine == .laterCheckIn)
            expect(flow.projection(for: surface).proposalState == .accepted)
        }
        expect(flow.acceptProposal(id) == .rejected(.notReviewable))
        expect(flow.declineProposal(id) == .rejected(.notReviewable))
        expect(flow.startEditingProposal() == .rejected(.notReviewable))
        expect(flow.illustrativeHistoryCards == history)
    }

    func testAdaptationStaleExpiredAndDeclinedActionsCannotApply() throws {
        var flow = StudyFlowState()
        flow.beginDisruption(.travel)
        flow.proposeAdaptation(routine: .laterCheckIn, effectiveDay: .november17)
        let staleID = try requireExpectedModelValue(flow.proposal?.id)
        flow.startEditingProposal()
        flow.updateEdit(routine: .simplerCheckIn, effectiveDay: .november16)
        flow.beginDisruption(.shift)
        expect(flow.proposalState == .stale)
        expect(flow.saveEdit() == .rejected(.stale))
        expect(flow.editDraft != nil && flow.acceptedPreview == nil)
        flow.cancelEdit()
        expect(flow.acceptProposal(staleID) == .rejected(.stale))
        expect(flow.startEditingProposal() == .rejected(.stale))
        expect(flow.declineProposal(staleID) == .applied, "An obsolete suggestion can still be dismissed")
        expect(flow.proposalState == .declined)
        expect(flow.acceptProposal(staleID) == .rejected(.notReviewable))
        flow.proposeAdaptation(routine: .simplerCheckIn, effectiveDay: .november19)
        let expiredID = try requireExpectedModelValue(flow.proposal?.id)
        expect(expiredID != staleID)
        flow.advanceSampleDay(to: .november18)
        expect(flow.proposalState == .expired)
        expect(flow.acceptProposal(expiredID) == .rejected(.expired))
        expect(flow.startEditingProposal() == .rejected(.expired))
        expect(flow.beginDisruption(.busyWeek) == .rejected(.fixtureWindowEnded))
        expect(flow.disruption == .shift)
        expect(flow.proposeAdaptation(routine: .laterCheckIn, effectiveDay: .november19) == .rejected(.expired))
        expect(flow.acceptedPreview == nil && flow.displayedRoutine == .usualCheckIn)
        expect(flow.declineProposal(expiredID) == .applied)
        expect(flow.declineProposal(staleID) == .rejected(.unknownPreview))
        var tooLate = StudyFlowState()
        tooLate.beginDisruption(.travel)
        tooLate.proposeAdaptation(routine: .laterCheckIn, effectiveDay: .november15)
        let lateID = try requireExpectedModelValue(tooLate.proposal?.id)
        tooLate.advanceSampleDay(to: .november15)
        expect(tooLate.acceptProposal(lateID) == .rejected(.futureDayRequired))
        expect(tooLate.acceptedPreview == nil)
    }

    func testAcceptedSampleSurvivesChangedCircumstancesWithoutHistoryRewrite() throws {
        var flow = StudyFlowState()
        flow.beginDisruption(.travel)
        flow.proposeAdaptation(routine: .laterCheckIn, effectiveDay: .november15)
        try flow.acceptProposal(requireExpectedModelValue(flow.proposal?.id))
        let accepted = flow.acceptedPreview
        let history = flow.illustrativeHistoryCards
        flow.advanceSampleDay(to: .november15)
        flow.beginDisruption(.shift)
        expect(flow.acceptedPreviewNeedsReview && flow.acceptedPreview == accepted)
        expect(flow.declaredWindow?.startDay == .november15)
        expect(flow.displayedRoutine == .laterCheckIn, "Changed context must not silently undo the previously accepted study choice")
        flow.proposeAdaptation(routine: .simplerCheckIn, effectiveDay: .november17)
        let next = try requireExpectedModelValue(flow.proposal)
        expect(next.before == .laterCheckIn)
        flow.declineProposal(next.id)
        expect(flow.acceptedPreview == accepted && flow.displayedRoutine == .laterCheckIn)
        flow.advanceSampleDay(to: .november18)
        let revisionAfterExpiry = flow.studyRevision
        flow.advanceSampleDay(to: .november19)
        expect(flow.studyRevision == revisionAfterExpiry)
        expect(flow.acceptedPreview == accepted && flow.displayedRoutine == .laterCheckIn)
        for surface in StudySurface.allCases {
            expect(flow.projection(for: surface).acceptedPreviewNeedsReview)
        }
        expect(flow.illustrativeHistoryCards == history)
    }

    func testReturnChoicesPropagateWithoutReofferingOrCompensation() {
        for choice: StudyReturnChoice in [.dismissed, .continuedBreak, .oneSmallStep] {
            var flow = StudyFlowState()
            flow.setEligibilityFixture(.illustrativeAvailable)
            let history = flow.illustrativeHistoryCards
            flow.chooseReturn(choice)
            for surface in StudySurface.allCases {
                let projection = flow.projection(for: surface)
                expect(!projection.returnPromptVisible)
                expect(projection.fastingPromptVisible == (choice != .continuedBreak))
                expect(!projection.optionalWeightPromptVisible)
            }
            flow.chooseReturn(.offered)
            expect(flow.returnChoice == choice)
            expect(flow.proposal == nil && flow.acceptedPreview == nil && flow.illustrativeHistoryCards == history)
            flow.chooseReturn(.continuedBreak)
            expect(!flow.projection(for: .today).fastingPromptVisible)
            flow.chooseReturn(.oneSmallStep)
            expect(flow.projection(for: .today).fastingPromptVisible, "Only a voluntary new choice resumes the illustrative available fixture")
        }
    }

    func testExperienceReviewCancelAndConfirmKeepRouterDraftsAndHistory() throws {
        var navigation = try makeStudyNavigation()
        var flow = StudyFlowState()
        navigation.setMedicationModeFromSettings(true)
        navigation.request(.medicationEditor)
        navigation.updateDraft("synthetic retained medication draft")
        navigation.keepDraftAndClose()
        navigation.request(.open(.learning))
        navigation.request(.food)
        navigation.updateDraft("synthetic retained meal draft")
        navigation.keepDraftAndClose()
        let snapshot = navigation
        let history = flow.illustrativeHistoryCards
        expect(StudyFlowBridge.requestExperience(navigation: navigation, flow: &flow, experience: .nonFasting, detail: .detailed) == .reviewRequired)
        expect(flow.experience == .fasting && flow.detail == .simple)
        expect(flow.experienceReview?.retainsSampleCard == true && flow.experienceReview?.retainsDrafts == true)
        expect(StudyFlowBridge.requestExperience(navigation: navigation, flow: &flow, experience: .maintenance, detail: .simple) == .rejected(.pendingDecision))
        expect(flow.experienceReview?.experience == .nonFasting)
        expect(flow.resolveExperience(keepSampleAndDrafts: false) == .cancelled)
        expect(flow.experience == .fasting && flow.detail == .simple && flow.experienceReview == nil)
        expect(navigation == snapshot && flow.illustrativeHistoryCards == history)
        StudyFlowBridge.requestExperience(navigation: navigation, flow: &flow, experience: .maintenance, detail: .detailed)
        expect(flow.resolveExperience(keepSampleAndDrafts: true) == .applied)
        expect(flow.experience == .maintenance && flow.detail == .detailed)
        expect(flow.activeSampleCardVisible && navigation == snapshot)
        expect(flow.illustrativeHistoryCards == history && flow.eligibilityFixture == .unknown)
        expect(flow.resolveExperience(keepSampleAndDrafts: true) == .rejected(.notReviewable))
    }

    func testExperienceCannotGrantEligibilityAndSuppressesPrompts() throws {
        var navigation = try makeStudyNavigation()
        var flow = StudyFlowState()
        StudyFlowBridge.endSampleTask(navigation: &navigation, flow: &flow)
        expect(!flow.activeSampleCardVisible)
        for fixture: StudyEligibilityFixture in [.unknown, .unavailable, .illustrativeAvailable] {
            flow.setEligibilityFixture(fixture)
            for experience in StudyExperience.allCases {
                for detail in StudyDetail.allCases {
                    expect(flow.requestExperience(experience, detail: detail, hasRetainedDraft: false) == .applied)
                    expect(flow.experienceReview == nil && flow.experience == experience && flow.detail == detail)
                    expect(flow.eligibilityFixture == fixture, "A voluntary preference is never eligibility clearance")
                    for surface in StudySurface.allCases {
                        let projection = flow.projection(for: surface)
                        let visible = experience == .fasting && fixture == .illustrativeAvailable
                        expect(projection.fastingPromptVisible == visible)
                        expect(projection.optionalWeightPromptVisible == (visible && detail == .detailed))
                    }
                }
            }
        }
        flow.setEligibilityFixture(.unknown)
        flow.requestExperience(.fasting, detail: .detailed, hasRetainedDraft: false)
        expect(!flow.projection(for: .today).fastingPromptVisible && !flow.projection(for: .today).optionalWeightPromptVisible)
        flow.requestExperience(.maintenance, detail: .simple, hasRetainedDraft: true)
        expect(flow.experienceReview?.retainsSampleCard == false && flow.experienceReview?.retainsDrafts == true)
    }

    func testSampleEndBypassesBothPendingDecisionsAndPreservesDrafts() throws {
        var navigation = try makeStudyNavigation()
        var flow = StudyFlowState()
        navigation.request(.food)
        navigation.updateDraft("synthetic pending food")
        navigation.request(.select(.explore))
        let drafts = navigation.drafts
        expect(navigation.pending != nil && navigation.presentation != nil)
        StudyFlowBridge.requestExperience(navigation: navigation, flow: &flow, experience: .nonFasting, detail: .detailed)
        expect(flow.experienceReview != nil)
        let history = flow.illustrativeHistoryCards
        StudyFlowBridge.endSampleTask(navigation: &navigation, flow: &flow)
        expect(navigation.pending == nil && navigation.presentation == nil && navigation.selected == .today)
        expect(navigation.focus == .todayEnd && navigation.notice == .endTaskOnly)
        expect(navigation.drafts == drafts && !navigation.medicationEnabled)
        expect(!flow.activeSampleCardVisible && flow.experienceReview == nil)
        expect(flow.experience == .fasting && flow.detail == .simple && flow.illustrativeHistoryCards == history)
        StudyFlowBridge.endSampleTask(navigation: &navigation, flow: &flow)
        expect(!flow.activeSampleCardVisible && navigation.drafts == drafts)
    }

    func testStudyIdentityInvalidatesOldPreviewsAndPresentationState() throws {
        var navigation = try makeStudyNavigation()
        var flow = StudyFlowState()
        flow.beginDisruption(.travel)
        flow.proposeAdaptation(routine: .laterCheckIn, effectiveDay: .november16)
        let previousID = try requireExpectedModelValue(flow.proposal?.id)
        flow.chooseReturn(.continuedBreak)
        flow.selectDataExample(.acknowledged)
        navigation.request(.food)
        navigation.updateDraft("synthetic private draft")
        StudyFlowBridge.clearIdentity(navigation: &navigation, flow: &flow)
        expect(navigation.studyIdentity == 1 && flow.studyIdentity == 1)
        expect(navigation.drafts.isEmpty && navigation.pending == nil && !navigation.medicationEnabled)
        expect(flow == StudyFlowState(studyIdentity: 1))
        flow.beginDisruption(.travel)
        flow.proposeAdaptation(routine: .simplerCheckIn, effectiveDay: .november16)
        let currentID = try requireExpectedModelValue(flow.proposal?.id)
        expect(currentID.ordinal == previousID.ordinal && currentID.studyIdentity != previousID.studyIdentity)
        expect(flow.acceptProposal(previousID) == .rejected(.unknownPreview))
        expect(flow.acceptedPreview == nil)
        var mismatched = StudyFlowState(studyIdentity: 0)
        let snapshot = mismatched
        expect(StudyFlowBridge.requestExperience(navigation: navigation, flow: &mismatched, experience: .maintenance, detail: .simple) == .rejected(.identityChanged))
        expect(mismatched == snapshot)
        StudyFlowBridge.endSampleTask(navigation: &navigation, flow: &mismatched)
        expect(mismatched.studyIdentity == navigation.studyIdentity && !mismatched.activeSampleCardVisible)
        expect(mismatched.proposal == nil && mismatched.dataExample == .missing)
    }

    func testStudyDataTruthAndRecoveryNeverInventDeliveryOrPermission() {
        expect(StudyDataExample.missing.value == .missing)
        expect(StudyDataExample.knownZero.value == .knownCount(0))
        expect(StudyDataExample.missing.value != StudyDataExample.knownZero.value)
        expect(StudyDataExample.unavailable.value == .unavailable)
        expect(StudyDataExample.draft.localTruth == .draft && StudyDataExample.draft.remoteTruth == .notRequested)
        expect(StudyDataExample.local.localTruth == .committed && StudyDataExample.local.remoteTruth == .notRequested)
        expect(StudyDataExample.pending.localTruth == .committed && StudyDataExample.pending.remoteTruth == .queued)
        expect(StudyDataExample.acknowledged.localTruth == .committed && StudyDataExample.acknowledged.remoteTruth == .acknowledged)
        expect(StudyDataExample.conflict.localTruth == .committed && StudyDataExample.conflict.remoteTruth == .conflicted)
        expect(StudyDataExample.stale.exampleLastSourceSuccess == .november14)
        expect(StudyDataExample.stale.exampleLastSourceAttempt == .november16)
        expect(StudyDataExample.stale.exampleLastSourceSuccess != StudyDataExample.stale.exampleLastSourceAttempt)
        for example in StudyDataExample.allCases {
            var flow = StudyFlowState()
            flow.selectDataExample(example)
            let history = flow.illustrativeHistoryCards
            let before = flow.dataExample
            expect(flow.outcome == .idle && before == example)
            expect(!example.provesPermissionDenied && !example.guaranteesBackupOrRestore)
            flow.explainRecovery()
            expect(flow.outcome == .recoveryExplanation && flow.dataExample == before)
            expect(flow.dataExample.remoteTruth == before.remoteTruth && flow.dataExample.value == before.value)
            expect(flow.illustrativeHistoryCards == history && flow.proposal == nil && flow.acceptedPreview == nil)
            if example != .stale {
                expect(example.exampleLastSourceAttempt == nil && example.exampleLastSourceSuccess == nil)
            }
        }
        expect(StudyDataExample.draft.recovery == .draft && StudyDataExample.pending.recovery == .queue)
        expect(StudyDataExample.conflict.recovery == .conflict && StudyDataExample.exportReceipt.recovery == .exportScope)
        for example: StudyDataExample in [.stale, .missing, .unavailable] {
            expect(example.recovery == .manualRoute && example.localTruth == .notObserved && example.remoteTruth == .unknown)
        }
    }
}
