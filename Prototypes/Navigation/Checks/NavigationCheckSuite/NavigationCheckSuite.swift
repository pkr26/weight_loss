import Foundation
import NavigationState

public struct CheckReport: Sendable {
    public let passedScenarios: Int
    public let assertions: Int
    public let failures: [String]
}

private enum MissingStudyFixture: Error { case value }
private enum RecordedModelInvariant: Error { case alreadyRecorded }

/// Dependency-free test harness; never part of the prototype app or production packages.
@MainActor
public final class NavigationCheckSuite {
    private var failures: [String] = []
    private var assertions = 0
    public init() {}

    func expect(_ condition: Bool, _ message: String = "Navigation invariant failed", file: StaticString = #filePath, line: UInt = #line) {
        assertions += 1
        if !condition {
            failures.append("\(file):\(line): \(message)")
        }
    }

    func fail(_ message: String, file: StaticString = #filePath, line: UInt = #line) {
        failures.append("\(file):\(line): \(message)")
    }

    func requireFixture<T>(_ value: T?) throws -> T {
        guard let value else { throw MissingStudyFixture.value }
        return value
    }

    func requireExpectedModelValue<T>(_ value: T?, _ message: String = "Expected model result was absent", file: StaticString = #filePath, line: UInt = #line) throws -> T {
        guard let value else {
            expect(false, message, file: file, line: line)
            throw RecordedModelInvariant.alreadyRecorded
        }
        return value
    }

    func requireExpectedNavigationState(label: String, order: [Destination] = [.today, .explore, .me], insertion: Int = 3) throws -> NavigationState {
        do {
            return try NavigationState(layout: ProvisionalLayout(label: label, baseOrder: order, medicationInsertionIndex: insertion))
        } catch is ProvisionalLayout.Invalid {
            return try requireExpectedModelValue(nil as NavigationState?, "Valid provisional layout was rejected by the model")
        }
    }

    private func makeState(order: [Destination] = [.today, .explore, .me], insertion: Int = 3) throws -> NavigationState {
        try requireExpectedNavigationState(label: "Synthetic provisional review · unknown source order", order: order, insertion: insertion)
    }

    private func expect<E: Error>(throws _: E.Type, _ action: () throws -> Void, file: StaticString = #filePath, line: UInt = #line) {
        assertions += 1
        do {
            try action()
            fail("Expected typed navigation validation error", file: file, line: line)
        } catch {
            if !(error is E) {
                fail("Unexpected validation error type", file: file, line: line)
            }
        }
    }

    public func run() async -> CheckReport {
        failures = []
        assertions = 0
        let scenarios: [(String, () throws -> Void)] = [
            ("testExplicitProvisionalConfigurationValidatesOrderAndInsertion", testExplicitProvisionalConfigurationValidatesOrderAndInsertion),
            ("testInitialStateHasNoMedicationOrInventedProgress", testInitialStateHasNoMedicationOrInventedProgress),
            ("testStacksPersistAndRouteOwnersStayCanonical", testStacksPersistAndRouteOwnersStayCanonical),
            ("testNativeBackOnlyShortensCurrentStack", testNativeBackOnlyShortensCurrentStack),
            ("testAddFoodReturnsToInitiatingStackAndFocusAndRetainsDraft", testAddFoodReturnsToInitiatingStackAndFocusAndRetainsDraft),
            ("testTodayFoodReturnsToItsOwnControl", testTodayFoodReturnsToItsOwnControl),
            ("testPendingNavigationRequiresExplicitResolutionAndCancelPreservesEditor", testPendingNavigationRequiresExplicitResolutionAndCancelPreservesEditor),
            ("testPendingNavigationSaveOrDiscardCompletesExactlyRequestedRoute", testPendingNavigationSaveOrDiscardCompletesExactlyRequestedRoute),
            ("testSessionSaveAndDiscardNeverLosePreviouslySavedDraft", testSessionSaveAndDiscardNeverLosePreviouslySavedDraft),
            ("testHiddenMedicationNavigationCannotEnableOrRevealPrivateRoute", testHiddenMedicationNavigationCannotEnableOrRevealPrivateRoute),
            ("testSelectedMedicationRemovalResolvesItsDirtyEditor", testSelectedMedicationRemovalResolvesItsDirtyEditor),
            ("testSelectedMedicationRemovalAlsoResolvesDirtyFoodEditor", testSelectedMedicationRemovalAlsoResolvesDirtyFoodEditor),
            ("testRemovalResolvesEachRelevantDraftWithoutSilentlySkippingSecond", testRemovalResolvesEachRelevantDraftWithoutSilentlySkippingSecond),
            ("testModeRemovalFromOtherRootKeepsRootAndPrivateSettingsRoute", testModeRemovalFromOtherRootKeepsRootAndPrivateSettingsRoute),
            ("testEndTaskInterruptsEvenPendingResolutionAndPreservesDraft", testEndTaskInterruptsEvenPendingResolutionAndPreservesDraft),
            ("testClosedLinksAreNavigationOnlyAndRejectMutationLikeInputs", testClosedLinksAreNavigationOnlyAndRejectMutationLikeInputs),
            ("testIncomingNavigationLinkRespectsDirtyDraftResolution", testIncomingNavigationLinkRespectsDirtyDraftResolution),
            ("testIdentitySwitchClearsPrivateStateAndPendingActionsWithoutTokenReuse", testIdentitySwitchClearsPrivateStateAndPendingActionsWithoutTokenReuse),
            ("testDraftLimitsPreservePreviousTextAndBounds", testDraftLimitsPreservePreviousTextAndBounds),
            ("testVisibleFocusForPreservedDetailAndModeRemoval", testVisibleFocusForPreservedDetailAndModeRemoval),
            ("testCleanAndSavedEditorNavigationDoesNotRequireResolution", testCleanAndSavedEditorNavigationDoesNotRequireResolution),
            ("testBoundedEventSequencesPreserveNavigationInvariants", testBoundedEventSequencesPreserveNavigationInvariants),
            ("testStudyDefaultsDoNotInventAvailabilityOrRecords", testStudyDefaultsDoNotInventAvailabilityOrRecords),
            ("testAdaptationRequiresDeclaredDisruptionAndFutureReview", testAdaptationRequiresDeclaredDisruptionAndFutureReview),
            ("testAdaptationEditCancelAndInvalidSavePreserveReviewedChoice", testAdaptationEditCancelAndInvalidSavePreserveReviewedChoice),
            ("testAdaptationAcceptanceAppliesOnlyAtFutureDay", testAdaptationAcceptanceAppliesOnlyAtFutureDay),
            ("testAdaptationStaleExpiredAndDeclinedActionsCannotApply", testAdaptationStaleExpiredAndDeclinedActionsCannotApply),
            ("testAcceptedSampleSurvivesChangedCircumstancesWithoutHistoryRewrite", testAcceptedSampleSurvivesChangedCircumstancesWithoutHistoryRewrite),
            ("testReturnChoicesPropagateWithoutReofferingOrCompensation", testReturnChoicesPropagateWithoutReofferingOrCompensation),
            ("testExperienceReviewCancelAndConfirmKeepRouterDraftsAndHistory", testExperienceReviewCancelAndConfirmKeepRouterDraftsAndHistory),
            ("testExperienceCannotGrantEligibilityAndSuppressesPrompts", testExperienceCannotGrantEligibilityAndSuppressesPrompts),
            ("testSampleEndBypassesBothPendingDecisionsAndPreservesDrafts", testSampleEndBypassesBothPendingDecisionsAndPreservesDrafts),
            ("testStudyIdentityInvalidatesOldPreviewsAndPresentationState", testStudyIdentityInvalidatesOldPreviewsAndPresentationState),
            ("testStudyDataTruthAndRecoveryNeverInventDeliveryOrPermission", testStudyDataTruthAndRecoveryNeverInventDeliveryOrPermission),
            ("testCleanAcceptedPreviewExpiryRequiresReviewExactlyOnce", testCleanAcceptedPreviewExpiryRequiresReviewExactlyOnce),
            ("testReselectingExperienceWithActiveCardAndDraftNeedsNoReview", testReselectingExperienceWithActiveCardAndDraftNeedsNoReview),
        ]
        var passed = 0
        for (name, scenario) in scenarios {
            let previousFailures = failures.count
            do { try scenario() }
            catch RecordedModelInvariant.alreadyRecorded {}
            catch { failures.append(name + ": required synthetic fixture unavailable") }
            if failures.count == previousFailures {
                passed += 1
            }
        }
        let receiptScenarios: [(String, () async throws -> Void)] = [
            ("testReceiptRealFileFreshStoreReloadAndMinimalPayload", testReceiptRealFileFreshStoreReloadAndMinimalPayload),
            ("testReceiptMalformedFutureAndUnavailableRemainUnknown", testReceiptMalformedFutureAndUnavailableRemainUnknown),
            ("testReceiptWriteErrorsNeverConfirmDismissalOrReset", testReceiptWriteErrorsNeverConfirmDismissalOrReset),
            ("testReceiptResetFencesBothOrdersOfPriorQueuedSave", testReceiptResetFencesBothOrdersOfPriorQueuedSave),
            ("testReceiptResetAndOldResetCannotOverwriteNewGeneration", testReceiptResetAndOldResetCannotOverwriteNewGeneration),
            ("testReceiptLateLoadsCannotOverrideNewChoiceOrIdentity", testReceiptLateLoadsCannotOverrideNewChoiceOrIdentity),
            ("testReceiptLateSaveAndCancellationRequireTruthfulReload", testReceiptLateSaveAndCancellationRequireTruthfulReload),
            ("testReceiptMismatchedWriteCompletionsCannotConfirm", testReceiptMismatchedWriteCompletionsCannotConfirm),
            ("testReceiptCancelledStoreWriteLeavesFileUntouched", testReceiptCancelledStoreWriteLeavesFileUntouched),
            ("testActualReceiptPortDoesNotTreatPermissionDenialAsMissing", testActualReceiptPortDoesNotTreatPermissionDenialAsMissing),
        ]
        for (name, scenario) in receiptScenarios {
            let previousFailures = failures.count
            do { try await scenario() }
            catch RecordedModelInvariant.alreadyRecorded {}
            catch { failures.append(name + ": required synthetic receipt fixture unavailable") }
            if failures.count == previousFailures {
                passed += 1
            }
        }
        return CheckReport(passedScenarios: passed, assertions: assertions, failures: failures)
    }

    func testExplicitProvisionalConfigurationValidatesOrderAndInsertion() throws {
        for invalid in [[], [.today], [.today, .today, .me], [.today, .explore, .meds], [.today, .explore, .me, .meds]] as [[Destination]] {
            expect(throws: ProvisionalLayout.Invalid.self) {
                _ = try ProvisionalLayout(label: "study", baseOrder: invalid, medicationInsertionIndex: 0)
            }
        }
        for invalid in [-1, 4] {
            expect(throws: ProvisionalLayout.Invalid.self) {
                _ = try ProvisionalLayout(label: "study", baseOrder: [.today, .explore, .me], medicationInsertionIndex: invalid)
            }
        }
        for label in ["", " \n\t"] {
            expect(throws: ProvisionalLayout.Invalid.self) {
                _ = try ProvisionalLayout(label: label, baseOrder: [.today, .explore, .me], medicationInsertionIndex: 0)
            }
        }
        for insertion in 0 ... 3 {
            var state = try makeState(order: [.explore, .today, .me], insertion: insertion)
            expect(state.destinations == [.explore, .today, .me])
            state.setMedicationModeFromSettings(true)
            let destinations = state.destinations
            expect(destinations.indices.contains(insertion) && destinations[insertion] == .meds)
            expect(state.destinations.count == 4)
            expect(state.layout.label.contains("provisional"))
        }
    }

    func testInitialStateHasNoMedicationOrInventedProgress() throws {
        let state = try makeState()
        expect(state.selected == .today)
        expect(state.medicationEnabled == false)
        expect(state.focus == .todayEnd)
        expect(state.presentation == nil)
        expect(state.drafts.isEmpty)
        expect(state.pending == nil)
        for destination in Destination.allCases {
            expect(state.path(for: destination).isEmpty)
        }
    }

    func testStacksPersistAndRouteOwnersStayCanonical() throws {
        var state = try makeState()
        state.request(.open(.plan))
        state.request(.open(.learning))
        state.request(.open(.history))
        expect(state.selected == .me)
        expect(state.path(for: .today) == [.plan])
        expect(state.path(for: .explore) == [.learning])
        expect(state.path(for: .me) == [.history])
        state.request(.select(.today))
        expect(state.path(for: .today) == [.plan])
        expect(state.focus == .globalAdd)
        state.request(.open(.activeChallenges))
        expect(state.selected == .me)
        expect(state.path(for: .me) == [.profile, .activeChallenges])
        state.request(.open(.completedChallenges))
        expect(state.path(for: .me) == [.achievements, .completedChallenges])
        state.request(.open(.medicationData))
        expect(state.path(for: .me) == [.profile, .settings, .medicationData])
        expect(!state.medicationEnabled)
        expect(Route.foodJournal.owner == .today)
        expect(Route.coach.owner == .explore)
        expect(Route.medicationSample.owner == .meds)
    }

    func testNativeBackOnlyShortensCurrentStack() throws {
        var state = try makeState()
        state.request(.open(.activeChallenges))
        let original = state.path(for: .me)
        state.popPath(to: [.settings], in: .me)
        expect(state.path(for: .me) == original)
        state.popPath(to: [.profile, .activeChallenges, .settings], in: .me)
        expect(state.path(for: .me) == original)
        state.popPath(to: [], in: .today)
        expect(state.selected == .me)
        state.popPath(to: [.profile], in: .me)
        expect(state.path(for: .me) == [.profile])
        state.popPath(to: [], in: .me)
        expect(state.path(for: .me).isEmpty)
    }

    func testAddFoodReturnsToInitiatingStackAndFocusAndRetainsDraft() throws {
        var state = try makeState()
        state.request(.open(.learning))
        state.request(.add)
        guard case let .addChooser(origin) = state.presentation else { fail("Missing Add chooser"); return }
        expect(origin.destination == .explore)
        expect(origin.path == [.learning])
        expect(origin.focus == .globalAdd)
        state.chooseFoodFromAdd()
        state.updateDraft("synthetic meal navigation text")
        let token = try requireExpectedModelValue(state.drafts[.food]?.token)
        expect(state.editingKind == .food)
        expect(state.focus == .draftInput)
        state.keepDraftAndClose()
        expect(state.selected == .explore)
        expect(state.path(for: .explore) == [.learning])
        expect(state.focus == .globalAdd)
        state.request(.select(.me))
        state.request(.food)
        expect(state.drafts[.food]?.token == token)
        expect(state.drafts[.food]?.text == "synthetic meal navigation text")
        state.keepDraftAndClose()
        expect(state.selected == .me)
        expect(state.focus == .globalAdd)
    }

    func testTodayFoodReturnsToItsOwnControl() throws {
        var state = try makeState()
        state.request(.food)
        state.updateDraft("sample")
        state.keepDraftAndClose()
        expect(state.focus == .todayFood)
        expect(state.selected == .today)
        state.request(.add)
        state.keepDraftAndClose()
        expect(state.focus == .globalAdd)
        expect(state.drafts[.food]?.text == "sample")
    }

    func testPendingNavigationRequiresExplicitResolutionAndCancelPreservesEditor() throws {
        var state = try makeState()
        state.request(.food)
        state.updateDraft("unsaved sample")
        let editor = state.presentation
        state.request(.select(.explore))
        expect(state.pending == .select(.explore))
        expect(state.pendingDraft == .food)
        expect(state.selected == .today)
        state.request(.open(.history))
        state.updateDraft("must not replace")
        state.keepDraftAndClose()
        state.saveEditorForSession()
        state.discardEditor()
        state.chooseFoodFromAdd()
        state.popPath(to: [], in: .today)
        state.setMedicationModeFromSettings(true)
        expect(state.pending == .select(.explore))
        expect(state.presentation == editor)
        expect(state.drafts[.food]?.text == "unsaved sample")
        expect(!state.medicationEnabled)
        state.resolve(.cancel)
        expect(state.pending == nil)
        expect(state.presentation == editor)
        expect(state.focus == .draftInput)
        expect(state.drafts[.food]?.isDirty == true)
        state.resolve(.discard)
        expect(state.presentation == editor)
    }

    func testPendingNavigationSaveOrDiscardCompletesExactlyRequestedRoute() throws {
        for resolution in [DraftResolution.saveForSession, .discard] {
            var state = try makeState()
            state.request(.food)
            state.updateDraft("unsaved")
            state.request(.open(.history))
            state.resolve(resolution)
            expect(state.presentation == nil)
            expect(state.selected == .me)
            expect(state.path(for: .me) == [.history])
            expect(state.pending == nil)
            if case .saveForSession = resolution {
                expect(state.drafts[.food]?.savedSessionText == "unsaved")
                expect(state.drafts[.food]?.isDirty == false)
            } else {
                expect(state.drafts[.food] == nil)
            }
        }
    }

    func testSessionSaveAndDiscardNeverLosePreviouslySavedDraft() throws {
        var state = try makeState()
        state.request(.food)
        state.updateDraft("session baseline")
        state.saveEditorForSession()
        expect(state.notice == .savedInSession)
        let token = state.drafts[.food]?.token
        state.request(.food)
        state.updateDraft("unaccepted replacement")
        state.discardEditor()
        expect(state.notice == .discarded)
        expect(state.drafts[.food]?.text == "session baseline")
        expect(state.drafts[.food]?.token == token)
        expect(state.presentation == nil)
    }

    func testHiddenMedicationNavigationCannotEnableOrRevealPrivateRoute() throws {
        for request in [NavigationRequest.select(.meds), .open(.medicationSample), .medicationEditor] {
            var state = try makeState()
            state.request(request)
            expect(!state.medicationEnabled)
            expect(state.selected == .me)
            expect(state.path(for: .me) == [.profile, .settings])
            expect(state.path(for: .meds).isEmpty)
            expect(state.presentation == nil)
            expect(state.focus == .medicationSetting)
            expect(state.notice == .hiddenMedication)
        }
    }

    func testSelectedMedicationRemovalResolvesItsDirtyEditor() throws {
        for resolution in [DraftResolution.saveForSession, .discard, .cancel] {
            var state = try makeState()
            state.setMedicationModeFromSettings(true)
            state.request(.open(.medicationSample))
            state.request(.medicationEditor)
            state.updateDraft("synthetic Meds text")
            let original = state.presentation
            state.setMedicationModeFromSettings(false)
            expect(state.medicationEnabled)
            expect(state.pending == .disableMedication)
            state.resolve(resolution)
            if case .cancel = resolution {
                expect(state.medicationEnabled)
                expect(state.selected == .meds)
                expect(state.presentation == original)
                expect(state.drafts[.medication]?.text == "synthetic Meds text")
            } else {
                expect(!state.medicationEnabled)
                expect(state.selected == .today)
                expect(state.focus == .todayEnd)
                expect(state.path(for: .meds).isEmpty)
                expect(state.presentation == nil)
                if case .saveForSession = resolution {
                    expect(state.drafts[.medication]?.savedSessionText == "synthetic Meds text")
                } else {
                    expect(state.drafts[.medication] == nil)
                }
                state.request(.open(.medicationData))
                expect(state.selected == .me)
                expect(!state.medicationEnabled)
            }
        }
    }

    func testSelectedMedicationRemovalAlsoResolvesDirtyFoodEditor() throws {
        for resolution in [DraftResolution.saveForSession, .discard, .cancel] {
            var state = try makeState()
            state.setMedicationModeFromSettings(true)
            state.request(.select(.meds))
            state.request(.food)
            state.updateDraft("synthetic food from Meds")
            state.setMedicationModeFromSettings(false)
            expect(state.pendingDraft == .food)
            state.resolve(resolution)
            if case .cancel = resolution {
                expect(state.medicationEnabled)
                expect(state.selected == .meds)
                expect(state.editingKind == .food)
                expect(state.drafts[.food]?.isDirty == true)
            } else {
                expect(!state.medicationEnabled)
                expect(state.selected == .today)
                expect(state.presentation == nil)
                expect(state.focus == .todayEnd)
            }
        }
    }

    func testRemovalResolvesEachRelevantDraftWithoutSilentlySkippingSecond() throws {
        var state = try makeState()
        state.setMedicationModeFromSettings(true)
        state.request(.medicationEditor)
        state.updateDraft("retained Meds draft")
        state.keepDraftAndClose()
        state.request(.food)
        state.updateDraft("active food draft")
        state.setMedicationModeFromSettings(false)
        expect(state.pendingDraft == .food)
        state.resolve(.saveForSession)
        expect(state.medicationEnabled)
        expect(state.pending == .disableMedication)
        expect(state.pendingDraft == .medication)
        expect(state.drafts[.food]?.savedSessionText == "active food draft")
        state.resolve(.cancel)
        expect(state.medicationEnabled)
        expect(state.selected == .meds)
        state.setMedicationModeFromSettings(false)
        state.resolve(.discard)
        expect(!state.medicationEnabled)
        expect(state.selected == .today)
        expect(state.drafts[.medication] == nil)
    }

    func testModeRemovalFromOtherRootKeepsRootAndPrivateSettingsRoute() throws {
        var state = try makeState()
        state.setMedicationModeFromSettings(true)
        state.request(.open(.settings))
        state.setMedicationModeFromSettings(false)
        expect(state.selected == .me)
        expect(state.path(for: .me) == [.settings])
        expect(state.focus == .medicationSetting)
        state.request(.open(.medicationData))
        expect(state.path(for: .me) == [.profile, .settings, .medicationData])
    }

    func testEndTaskInterruptsEvenPendingResolutionAndPreservesDraft() throws {
        var state = try makeState()
        state.setMedicationModeFromSettings(true)
        state.request(.medicationEditor)
        state.updateDraft("retain this sample")
        state.setMedicationModeFromSettings(false)
        expect(state.pending != nil)
        state.request(.syntheticEnd)
        expect(state.selected == .today)
        expect(state.path(for: .today).isEmpty)
        expect(state.focus == .todayEnd)
        expect(state.notice == .endTaskOnly)
        expect(state.pending == nil)
        expect(state.pendingDraft == nil)
        expect(state.presentation == nil)
        expect(state.drafts[.medication]?.text == "retain this sample")
        expect(state.medicationEnabled)
    }

    func testClosedLinksAreNavigationOnlyAndRejectMutationLikeInputs() throws {
        let allowed = [
            "today": NavigationRequest.select(.today), "explore": .select(.explore), "me": .select(.me),
            "meds": .select(.meds), "food": .food, "history": .open(.history),
            "achievements": .open(.achievements), "challenge-catalog": .open(.challengeCatalog),
            "active-challenges": .open(.activeChallenges), "completed-challenges": .open(.completedChallenges),
            "settings": .open(.settings),
        ]
        for (path, request) in allowed {
            expect(PrototypeLink.parse("prototype-nav://open/" + path) == request)
        }
        let rejected = ["https://open/today", "prototype-nav://other/today", "prototype-nav://open/today?enabled=true",
                        "prototype-nav://open/meds?enable=1", "prototype-nav://open/food?confirm=true",
                        "prototype-nav://open/delete", "prototype-nav://open/export", "prototype-nav://open/fast.end",
                        "prototype-nav://open/history/record-id", "prototype-nav://open/%74oday", "prototype-nav://open/today#private",
                        "prototype-nav://user@open/today", "prototype-nav://user:secret@open/today", "prototype-nav://open:80/today",
                        "prototype-nav://open/today/", "prototype-nav://open/today?", "prototype-nav://open/today#", "not a URL", ""]
        for input in rejected {
            expect(PrototypeLink.parse(input) == nil, "Must reject study input")
        }
        var state = try makeState()
        state.receivePrototypeLink("prototype-nav://open/meds")
        expect(!state.medicationEnabled)
        expect(state.path(for: .me) == [.profile, .settings])
        state.receivePrototypeLink("prototype-nav://open/meds?enable=1")
        expect(!state.medicationEnabled)
        expect(state.notice == .rejectedLink)
    }

    func testIncomingNavigationLinkRespectsDirtyDraftResolution() throws {
        var state = try makeState()
        state.request(.food)
        state.updateDraft("sample")
        state.receivePrototypeLink("prototype-nav://open/history")
        expect(state.pending == .open(.history))
        expect(state.selected == .today)
        state.resolve(.saveForSession)
        expect(state.selected == .me)
        expect(state.path(for: .me) == [.history])
    }

    func testIdentitySwitchClearsPrivateStateAndPendingActionsWithoutTokenReuse() throws {
        var state = try makeState()
        state.setMedicationModeFromSettings(true)
        state.request(.open(.medicationSample))
        state.request(.medicationEditor)
        state.updateDraft("sample identity A")
        let previousToken = try requireExpectedModelValue(state.drafts[.medication]?.token)
        state.request(.open(.history))
        state.clearStudyIdentity()
        expect(state.studyIdentity == 1)
        expect(!state.medicationEnabled)
        expect(state.selected == .today)
        expect(state.focus == .todayEnd)
        expect(state.notice == .identityCleared)
        expect(state.presentation == nil)
        expect(state.pending == nil)
        expect(state.pendingDraft == nil)
        expect(state.drafts.isEmpty)
        for destination in Destination.allCases {
            expect(state.path(for: destination).isEmpty)
        }
        state.resolve(.saveForSession)
        expect(state.selected == .today)
        state.receivePrototypeLink("prototype-nav://open/meds")
        expect(!state.medicationEnabled)
        expect(state.selected == .me)
        state.request(.food)
        expect(try requireExpectedModelValue(state.drafts[.food]?.token) > previousToken)
    }

    func testDraftLimitsPreservePreviousTextAndBounds() throws {
        var state = try makeState()
        state.updateDraft("not editing")
        expect(state.drafts.isEmpty)
        state.chooseFoodFromAdd()
        expect(state.presentation == nil)
        state.request(.food)
        let boundary = String(repeating: "x", count: 2000)
        state.updateDraft(boundary)
        expect(state.drafts[.food]?.text == boundary)
        state.updateDraft(boundary + "x")
        expect(state.notice == .draftLimit)
        expect(state.drafts[.food]?.text == boundary)
        state.updateDraft("")
        expect(state.drafts[.food]?.isDirty == false)
        state.saveEditorForSession()
        state.saveEditorForSession()
        state.discardEditor()
        expect(state.presentation == nil)
    }

    func testVisibleFocusForPreservedDetailAndModeRemoval() throws {
        var state = try makeState()
        state.request(.select(.explore))
        expect(state.focus == .root(.explore))
        state.request(.open(.learning))
        expect(state.focus == .globalAdd)
        state.request(.select(.today))
        expect(state.focus == .todayEnd)
        state.request(.open(.plan))
        expect(state.focus == .globalAdd)
        state.request(.food)
        state.keepDraftAndClose()
        expect(state.focus == .globalAdd)
        state.setMedicationModeFromSettings(true)
        state.request(.select(.meds))
        expect(state.focus == .root(.meds))
        state.request(.open(.medicationSample))
        state.request(.medicationEditor)
        state.keepDraftAndClose()
        expect(state.focus == .globalAdd)
        state.setMedicationModeFromSettings(false)
        expect(state.selected == .today)
        expect(state.path(for: .today) == [.plan])
        expect(state.focus == .globalAdd)
        state.popPath(to: [], in: .today)
        expect(state.focus == .todayEnd)
    }

    func testCleanAndSavedEditorNavigationDoesNotRequireResolution() throws {
        var state = try makeState()
        state.request(.food)
        state.request(.select(.explore))
        expect(state.pending == nil)
        expect(state.presentation == nil)
        expect(state.selected == .explore)
        state.request(.food)
        state.updateDraft("retained in session")
        state.saveEditorForSession()
        state.request(.food)
        state.request(.open(.history))
        expect(state.pending == nil)
        expect(state.presentation == nil)
        expect(state.drafts[.food]?.text == "retained in session")
        expect(state.selected == .me)
    }

    func testBoundedEventSequencesPreserveNavigationInvariants() throws {
        let requests: [NavigationRequest] = [
            .select(.today), .select(.explore), .select(.me), .select(.meds),
            .open(.plan), .open(.settings), .open(.activeChallenges), .open(.completedChallenges),
            .open(.medicationData), .open(.medicationSample), .add, .food, .medicationEditor,
            .disableMedication, .syntheticEnd,
        ]
        // Exhaustive length-three request sequences, alternating a synthetic text edit and mode choice.
        // This checks relationships across states rather than repeating a reducer implementation.
        for first in requests {
            for second in requests {
                for third in requests {
                    var state = try makeState()
                    state.setMedicationModeFromSettings(true)
                    for request in [first, second, third] {
                        state.request(request)
                        state.chooseFoodFromAdd()
                        state.updateDraft("synthetic sequence")
                        expect(state.destinations.contains(state.selected))
                        expect((state.pending == nil) == (state.pendingDraft == nil))
                        for destination in Destination.allCases {
                            expect(state.path(for: destination).allSatisfy { $0.owner == destination })
                        }
                        if !state.medicationEnabled {
                            expect(state.path(for: .meds).isEmpty)
                            expect(state.editingKind != .medication)
                        }
                        if case let .editor(_, origin) = state.presentation {
                            expect(origin.studyIdentity == state.studyIdentity)
                        }
                    }
                    state.request(.syntheticEnd)
                    expect(state.selected == .today)
                    expect(state.presentation == nil)
                    expect(state.pending == nil)
                    expect(state.focus == .todayEnd)
                }
            }
        }
    }
}
