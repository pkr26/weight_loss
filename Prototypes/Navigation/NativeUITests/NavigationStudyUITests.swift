import XCTest

/// Planned native checks. This source has not run without full Xcode/iOS SDKs.
@MainActor
final class NavigationStudyUITests: XCTestCase {
    private enum MissingControl: Error { case unavailable }

    func testExplicitLayoutAndSyntheticEndAreDiscoverable() {
        let app = XCUIApplication()
        app.launch()
        app.buttons["layout.provisionalA"].tap()
        XCTAssertTrue(app.buttons["today.endSample"].waitForExistence(timeout: 5))
        app.buttons["today.endSample"].tap()
        XCTAssertTrue(app.staticTexts["study.notice"].label.contains("No fast exists or was changed"))
    }

    func testGlobalAddPreservesDraftAcrossSupportedTabReturn() {
        let app = XCUIApplication()
        app.launch()
        app.buttons["layout.provisionalA"].tap()
        app.tabBars.buttons["Explore"].tap()
        app.buttons["global.add"].tap()
        app.buttons["add.food"].tap()
        let field = app.textFields["editor.text"]
        XCTAssertTrue(field.waitForExistence(timeout: 5))
        field.tap()
        field.typeText("synthetic navigation text")
        app.buttons["editor.keep"].tap()
        app.tabBars.buttons["Me"].tap()
        app.buttons["global.add"].tap()
        app.buttons["add.food"].tap()
        XCTAssertEqual(app.textFields["editor.text"].value as? String, "synthetic navigation text")
    }

    func testHiddenMedicationLinkDoesNotEnableTab() {
        let app = XCUIApplication()
        app.launch()
        app.buttons["layout.provisionalA"].tap()
        let field = app.textFields["study.linkInput"]
        field.tap()
        field.press(forDuration: 1)
        // Entering a link is a study input, not registering a production URL scheme.
        field.typeText(String(repeating: XCUIKeyboardKey.delete.rawValue, count: 100))
        field.typeText("prototype-nav://open/meds")
        app.buttons["study.openLink"].tap()
        XCTAssertFalse(app.tabBars.buttons["Meds"].exists)
        XCTAssertTrue(app.switches["settings.medsMode"].exists)
    }

    func testAdaptationRequiresReviewAndKeepsCancelledEditAndDecline() throws {
        let app = try launchFreshStudy()
        defer { finishStudy(app) }
        try resetStudy(app)
        try openSection(app, id: "study.disruption", title: "A disrupted sample week", anchor: "study.adaptation.propose")
        try tap(app.buttons["Travel example"], in: app)
        try tap(app.buttons["study.adaptation.propose"], in: app)
        try expectLabel(node(app, "study.adaptation.state"), contains: "Ready for your review", in: app)
        try expectLabel(app.staticTexts["Today preview: Usual sample check-in"], contains: "Usual", in: app)
        try tap(app.buttons["Edit sample preview"], in: app)
        try selectMenu(app, control: menuControl(app, label: "Edit sample check-in"), option: "Simpler sample check-in")
        try tap(app.buttons["Cancel preview edit"], in: app)
        try expectLabel(app.staticTexts["After: Later sample check-in"], contains: "Later", in: app)
        try tap(app.buttons["Shift example"], in: app)
        try tap(app.buttons["study.adaptation.accept"], in: app)
        try expectLabel(node(app, "study.adaptation.state"), contains: "Circumstances changed", in: app)
        try expectLabel(node(app, "study.flowOutcome"), contains: "outdated or unavailable", in: app)
        try tap(app.buttons["study.adaptation.propose"], in: app)
        try tap(app.buttons["study.adaptation.decline"], in: app)
        try expectLabel(node(app, "study.adaptation.state"), contains: "Declined; no change applied", in: app)
        try expectLabel(app.staticTexts["Today preview: Usual sample check-in"], contains: "Usual", in: app)
    }

    func testAdaptationAppliesAtFutureDayAndRejectsExpiredPreview() throws {
        let app = try launchFreshStudy()
        defer { finishStudy(app) }
        try resetStudy(app)
        try openSection(app, id: "study.disruption", title: "A disrupted sample week", anchor: "study.adaptation.propose")
        try tap(app.buttons["Busy-week example"], in: app)
        try tap(app.buttons["study.adaptation.propose"], in: app)
        try tap(app.buttons["study.adaptation.accept"], in: app)
        try expectLabel(node(app, "study.adaptation.state"), contains: "Accepted for this study only", in: app)
        try expectLabel(app.staticTexts["Today preview: Usual sample check-in"], contains: "Usual", in: app)
        try tap(app.buttons["Advance sample clock to Nov 16"], in: app)
        for label in ["Today preview", "Reminder preview · nothing scheduled", "Coach preview · no model or advice"] {
            try expectLabel(app.staticTexts[label + ": Later sample check-in"], contains: "Later sample check-in", in: app)
        }
        try selectMenu(app, control: menuControl(app, label: "Sample future effective day"), option: "Nov 19, 2026 · sample day")
        try tap(app.buttons["study.adaptation.propose"], in: app)
        try tap(app.buttons["Advance sample clock to Nov 18 · review expires"], in: app)
        try tap(app.buttons["study.adaptation.accept"], in: app)
        try expectLabel(node(app, "study.adaptation.state"), contains: "Review window expired", in: app)
        try expectLabel(node(app, "study.flowOutcome"), contains: "fixed study window ended", in: app)
        try openSection(app, id: "study.experience", title: "Choose a sample experience", anchor: "study.experience.choice")
        try expectLabel(app.staticTexts["Earlier sample day · no entry recorded"], contains: "no entry", in: app)
    }

    func testSavedReturnDismissalSurvivesTabChangeAndProcessRelaunch() throws {
        let app = try launchFreshStudy()
        defer { finishStudy(app) }
        try resetStudy(app)
        try openSection(app, id: "study.comeback", title: "Return or continue a sample break", anchor: "study.receipt.status")
        try tap(app.buttons["study.receipt.dismiss"], in: app)
        try expectLabel(node(app, "study.receipt.status"), contains: "write confirmed", in: app)
        try tap(app.tabBars.buttons["Explore"], in: app)
        try openSection(app, id: "study.comeback", title: "Return or continue a sample break", anchor: "study.receipt.status")
        try expectLabel(app.staticTexts["Return card dismissed for this study identity"], contains: "dismissed", in: app)
        app.terminate()
        app.launch()
        try tap(app.buttons["layout.provisionalA"], in: app)
        try openSection(app, id: "study.comeback", title: "Return or continue a sample break", anchor: "study.receipt.status")
        try expectLabel(node(app, "study.receipt.status"), contains: "read from this device", in: app)
        try expectLabel(app.staticTexts["Confirmed UI receipt: return card dismissed."], contains: "dismissed", in: app)
        XCTAssertFalse(app.buttons["study.receipt.dismiss"].exists, "Restored dismissal must not re-offer its return card")
        XCTAssertFalse(app.tabBars.buttons["Meds"].exists, "Restoring a UI receipt cannot enable Meds")
    }

    func testPreferenceCancelRetainsDraftAndUnknownEligibilityCannotGrantPrompts() throws {
        let app = try launchFreshStudy()
        defer { finishStudy(app) }
        try resetStudy(app)
        try tap(app.buttons["today.food"], in: app)
        let field = node(app, "editor.text")
        try tap(field, in: app)
        field.typeText("synthetic native retained draft")
        try tap(app.buttons["editor.keep"], in: app)
        try openSection(app, id: "study.experience", title: "Choose a sample experience", anchor: "study.experience.choice")
        try selectMenu(app, control: node(app, "study.experience.choice"), option: "Non-fasting preference")
        try tap(app.buttons["study.experience.cancel"], in: app)
        try tap(app.buttons["today.food"], in: app)
        XCTAssertTrue(field.waitForExistence(timeout: 5))
        XCTAssertEqual(field.value as? String, "synthetic native retained draft")
        try tap(app.buttons["editor.keep"], in: app)
        try openSection(app, id: "study.experience", title: "Choose a sample experience", anchor: "study.experience.choice")
        try selectMenu(app, control: node(app, "study.experience.choice"), option: "Non-fasting preference")
        try tap(app.buttons["study.experience.confirm"], in: app)
        try expectLabel(app.staticTexts["Sample fasting prompts are unavailable or suppressed."], contains: "suppressed", in: app)
        try expectLabel(app.staticTexts["Illustrative active-fast card retained. Sample End remains available."], contains: "retained", in: app)
        try selectMenu(app, control: node(app, "study.experience.choice"), option: "Fasting preference")
        try tap(app.buttons["study.experience.confirm"], in: app)
        try expectLabel(app.staticTexts["Sample fasting prompts are unavailable or suppressed."], contains: "suppressed", in: app)
        try expectLabel(app.staticTexts["Optional sample weight prompts hidden."], contains: "hidden", in: app)
        try selectMenu(app, control: node(app, "study.experience.choice"), option: "Maintenance preference · no calculated prescription")
        XCTAssertTrue(app.buttons["study.experience.cancel"].exists)
        try tap(app.buttons["today.endSample"], in: app)
        try expectLabel(node(app, "study.notice"), contains: "No fast exists or was changed", in: app)
        try tap(app.buttons["today.food"], in: app)
        XCTAssertTrue(field.waitForExistence(timeout: 5))
        XCTAssertEqual(field.value as? String, "synthetic native retained draft")
        try tap(app.buttons["editor.endSample"], in: app)
    }

    func testDataStatusSeparatesMissingZeroQueueAndAcknowledgment() throws {
        let app = try launchFreshStudy()
        defer { finishStudy(app) }
        try resetStudy(app)
        try openSection(app, id: "study.dataStatus", title: "Understand sample data status", anchor: "study.status.choice")
        let explanation = node(app, "study.status.explanation")
        try expectLabel(explanation, contains: "Missing is not measured zero or proof of denied permission", in: app)
        try selectMenu(app, control: node(app, "study.status.choice"), option: "Explicit known zero")
        try expectLabel(explanation, contains: "explicitly recorded synthetic count of 0", in: app)
        try selectMenu(app, control: node(app, "study.status.choice"), option: "Pending")
        try expectLabel(explanation, contains: "Queued does not mean acknowledged", in: app)
        try tap(app.buttons["Explain this example's recovery route"], in: app)
        try expectLabel(node(app, "study.status.recovery"), contains: "does not deliver it or manufacture acknowledgment", in: app)
        try expectLabel(explanation, contains: "Queued does not mean acknowledged", in: app)
        try selectMenu(app, control: node(app, "study.status.choice"), option: "Acknowledged")
        try expectLabel(explanation, contains: "no server connection exists", in: app)
        try selectMenu(app, control: node(app, "study.status.choice"), option: "Unavailable")
        try expectLabel(explanation, contains: "Value and permission conclusion remain unknown", in: app)
    }

    func testExploreAndMeShowTheSameOriginalStudyAttempt() throws {
        let app = try launchFreshStudy()
        defer { finishStudy(app) }
        try resetStudy(app)
        try tap(app.tabBars.buttons["Explore"], in: app)
        try tap(app.buttons["Discover sample challenges"], in: app)
        try tap(app.buttons["Inspect active sample in Me"], in: app)
        try expectLabel(node(app, "study.challenge.attempt"), contains: "STUDY-ATTEMPT-A", in: app)
        let firstIdentity = node(app, "study.challenge.attempt").label
        try tap(app.navigationBars.buttons["Profile"], in: app)
        try tap(app.navigationBars.buttons["Me"], in: app)
        try tap(app.buttons["Active sample challenges"], in: app)
        try expectLabel(node(app, "study.challenge.attempt"), contains: "STUDY-ATTEMPT-A", in: app)
        XCTAssertEqual(node(app, "study.challenge.attempt").label, firstIdentity)
    }

    func testIdentityReviewCancelAndEndPreserveDraftModeAndPrivateStack() throws {
        let app = try launchFreshStudy()
        defer { finishStudy(app) }
        try resetStudy(app)
        try tap(app.tabBars.buttons["Me"], in: app)
        try tap(app.buttons["me.settings"], in: app)
        try tap(app.switches["settings.medsMode"], in: app)
        try tap(app.buttons["Return to Today / End task"], in: app)
        try tap(app.buttons["today.food"], in: app)
        let field = node(app, "editor.text")
        try tap(field, in: app)
        field.typeText("synthetic clear-review draft")
        try tap(app.buttons["editor.keep"], in: app)
        try tap(app.buttons["study.clearIdentity"], in: app)
        try tap(app.buttons["study.identity.cancel"], in: app)
        XCTAssertTrue(app.tabBars.buttons["Meds"].exists)
        try tap(app.buttons["today.food"], in: app)
        XCTAssertTrue(field.waitForExistence(timeout: 5))
        XCTAssertEqual(field.value as? String, "synthetic clear-review draft")
        try tap(app.buttons["editor.keep"], in: app)
        try tap(app.tabBars.buttons["Me"], in: app)
        XCTAssertTrue(app.switches["settings.medsMode"].waitForExistence(timeout: 5), "Cancel must retain the private Settings stack")
        try tap(app.buttons["Return to Today / End task"], in: app)
        try openSection(app, id: "study.comeback", title: "Return or continue a sample break", anchor: "study.receipt.status")
        try tap(app.buttons["study.identity.reviewFromReturn"], in: app)
        try tap(app.buttons["study.identity.end"], in: app)
        XCTAssertTrue(app.tabBars.buttons["Meds"].exists, "End inside the review must not reset identity/mode")
        try tap(app.buttons["today.food"], in: app)
        XCTAssertTrue(field.waitForExistence(timeout: 5))
        XCTAssertEqual(field.value as? String, "synthetic clear-review draft")
        try tap(app.buttons["editor.keep"], in: app)
        try resetStudy(app)
        XCTAssertFalse(app.tabBars.buttons["Meds"].exists)
        try tap(app.buttons["today.food"], in: app)
        XCTAssertTrue(field.waitForExistence(timeout: 5))
        XCTAssertNotEqual(field.value as? String, "synthetic clear-review draft", "Confirmed study clear must not restore the previous draft")
        try tap(app.buttons["editor.endSample"], in: app)
    }

    func testUnavailableLearningShowsReviewTruthAndManualEndRecovery() throws {
        let app = try launchFreshStudy()
        defer { finishStudy(app) }
        try resetStudy(app)
        try tap(app.tabBars.buttons["Explore"], in: app)
        try tap(app.buttons["Learning route"], in: app)
        try expectLabel(node(app, "study.content.version"), contains: "NAV16-v1", in: app)
        try expectLabel(node(app, "study.content.review"), contains: "unknown · Approver: none", in: app)
        try expectLabel(node(app, "study.content.unreviewed"), contains: "unavailable", in: app)
        try expectLabel(node(app, "study.content.retired"), contains: "unavailable", in: app)
        try expectLabel(node(app, "study.content.modelUnavailable"), contains: "no approved model supplied", in: app)
        try tap(app.buttons["study.content.manual"], in: app)
        let field = node(app, "editor.text")
        try tap(field, in: app)
        field.typeText("synthetic unavailable-learning draft")
        try tap(app.buttons["editor.keep"], in: app)
        try expectLabel(node(app, "study.content.version"), contains: "NAV16-v1", in: app)
        try tap(app.buttons["study.content.end"], in: app)
        try expectLabel(node(app, "study.notice"), contains: "No fast exists or was changed", in: app)
    }

    private func launchFreshStudy() throws -> XCUIApplication {
        let app = XCUIApplication()
        app.terminate()
        app.launch()
        try tap(app.buttons["layout.provisionalA"], in: app)
        return app
    }

    private func resetStudy(_ app: XCUIApplication) throws {
        if app.buttons["editor.endSample"].exists {
            try tap(app.buttons["editor.endSample"], in: app)
        }
        try tap(app.tabBars.buttons["Today"], in: app)
        try tap(app.buttons["study.clearIdentity"], in: app)
        try tap(app.buttons["study.identity.confirm"], in: app)
        try openSection(app, id: "study.comeback", title: "Return or continue a sample break", anchor: "study.receipt.status")
        try expectLabel(node(app, "study.receipt.status"), contains: "reset confirmed", in: app)
        try tap(disclosure(app, id: "study.comeback", title: "Return or continue a sample break"), in: app)
    }

    private func finishStudy(_ app: XCUIApplication) {
        do { try resetStudy(app) }
        catch { XCTFail("Visible study-only receipt cleanup did not confirm reset") }
        app.terminate()
    }

    private func node(_ app: XCUIApplication, _ identifier: String) -> XCUIElement {
        app.descendants(matching: .any).matching(identifier: identifier).firstMatch
    }

    private func disclosure(_ app: XCUIApplication, id: String, title: String) -> XCUIElement {
        app.buttons[id].exists ? app.buttons[id] : app.buttons[title]
    }

    private func openSection(_ app: XCUIApplication, id: String, title: String, anchor: String) throws {
        if !node(app, anchor).exists {
            try tap(disclosure(app, id: id, title: title), in: app)
        }
        try reveal(node(app, anchor), in: app)
    }

    private func selectMenu(_ app: XCUIApplication, control: XCUIElement, option: String) throws {
        try tap(control, in: app)
        try tap(app.buttons.matching(identifier: option).firstMatch, in: app)
    }

    private func menuControl(_ app: XCUIApplication, label: String) -> XCUIElement {
        let predicate = NSPredicate(format: "label BEGINSWITH %@", label)
        return app.buttons.matching(predicate).firstMatch
    }

    private func tap(_ element: XCUIElement, in app: XCUIApplication) throws {
        try reveal(element, in: app)
        element.tap()
    }

    private func reveal(_ element: XCUIElement, in app: XCUIApplication) throws {
        _ = element.waitForExistence(timeout: 5)
        for direction in [true, false] {
            for _ in 0 ..< 14 {
                if element.exists, element.isHittable {
                    return
                }
                if direction {
                    app.swipeUp()
                } else {
                    app.swipeDown()
                }
            }
        }
        XCTFail("Expected visible study control was unavailable: \(element.identifier)")
        throw MissingControl.unavailable
    }

    private func expectLabel(_ element: XCUIElement, contains text: String, in app: XCUIApplication) throws {
        try reveal(element, in: app)
        let predicate = NSPredicate(format: "label CONTAINS %@", text)
        let expectation = XCTNSPredicateExpectation(predicate: predicate, object: element)
        XCTAssertEqual(XCTWaiter.wait(for: [expectation], timeout: 5), .completed)
    }
}
