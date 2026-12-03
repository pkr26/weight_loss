import XCTest

/// Native checks for the isolated synthetic study.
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

    func testEndRemainsInViewAtLargestAccessibilityTextSize() throws {
        try checkEndAtLargestTextSize()
    }

    func testDarkAppearanceEndRemainsInViewAtLargestAccessibilityTextSize() throws {
        try checkEndAtLargestTextSize(darkAppearance: true)
    }

    private func checkEndAtLargestTextSize(darkAppearance: Bool = false) throws {
        let app = XCUIApplication()
        if darkAppearance { app.launchEnvironment["NAVIGATION_STUDY_TEST_APPEARANCE"] = "dark" }
        app.launchArguments = ["-UIPreferredContentSizeCategoryName", "UICTContentSizeCategoryL"]
        app.launch()
        try tap(app.buttons["layout.provisionalA"], in: app)
        let endButtons = app.buttons.matching(identifier: "today.endSample")
        let end = endButtons.firstMatch
        XCTAssertTrue(end.waitForExistence(timeout: 5))
        XCTAssertEqual(endButtons.count, 1, "Today must expose exactly one End button at standard text size")
        let comparisonLayoutIDs = darkAppearance ? ["study.layout.dark"] : ["study.layout", "study.layout.dark"]
        let comparisonLayout = app.staticTexts.matching(NSPredicate(format: "identifier IN %@", comparisonLayoutIDs)).firstMatch
        XCTAssertTrue(comparisonLayout.waitForExistence(timeout: 5))
        let navigationBar = app.navigationBars["Today"]
        XCTAssertTrue(navigationBar.waitForExistence(timeout: 5))
        let standardTitleBar = navigationBar.frame
        let standardHeight = end.frame.height
        XCTAssertGreaterThan(standardHeight, 0)
        app.terminate()

        app.launchArguments = ["-UIPreferredContentSizeCategoryName", "UICTContentSizeCategoryAccessibilityXXXL"]
        app.launch()
        try tap(app.buttons["layout.provisionalA"], in: app)
        XCTAssertTrue(end.waitForExistence(timeout: 5))
        XCTAssertEqual(endButtons.count, 1, "Today must expose exactly one End button at the largest text size")
        let largestLayoutIDs = darkAppearance
            ? ["study.layout.accessibility5.dark"] : ["study.layout.accessibility5", "study.layout.accessibility5.dark"]
        let largestLayout = app.staticTexts.matching(NSPredicate(format: "identifier IN %@", largestLayoutIDs)).firstMatch
        XCTAssertTrue(largestLayout.waitForExistence(timeout: 5), "The view must resolve the effective text size and requested appearance")
        XCTAssertGreaterThan(end.frame.height, standardHeight, "The larger setting must actually change the End button")
        XCTAssertTrue(navigationBar.waitForExistence(timeout: 5))
        let accessibilityTitleBar = navigationBar.frame
        let title = navigationBar.staticTexts["Today"]
        let addButton = navigationBar.buttons["global.add"]
        XCTAssertTrue(title.waitForExistence(timeout: 5))
        XCTAssertTrue(addButton.waitForExistence(timeout: 5))
        let titleFrame = title.frame
        let addFrame = addButton.frame
        XCTAssertFalse(titleFrame.isEmpty)
        XCTAssertFalse(addFrame.isEmpty)
        XCTAssertTrue(addFrame.minY <= titleFrame.midY && titleFrame.midY < addFrame.maxY,
                      "Largest-text Today title \(titleFrame) must be inline with Add \(addFrame) to leave room for End")
        let window = app.windows.firstMatch.frame
        let top = max(window.minY, accessibilityTitleBar.maxY)
        let bottom = min(window.maxY, app.tabBars.firstMatch.frame.minY)
        let viewport = CGRect(x: window.minX, y: top, width: window.width, height: bottom - top)
        XCTAssertTrue(viewport.contains(end.frame), "End must fit fully between the navigation and tab bars without scrolling")
        XCTAssertGreaterThanOrEqual(end.frame.width, 44)
        XCTAssertGreaterThanOrEqual(end.frame.height, 44)
        XCTAssertEqual(end.label, "End sample fast")
        XCTAssertTrue(end.isHittable)
        if darkAppearance {
            let screenshot = XCTAttachment(screenshot: app.screenshot())
            screenshot.name = "Dark appearance, largest text, before End"
            screenshot.lifetime = .keepAlways
            add(screenshot)
            let geometry = XCTAttachment(string: """
                Largest-text End: \(end.frame)
                Visible viewport: \(viewport)
                Standard navigation bar: \(standardTitleBar)
                Accessibility navigation bar: \(accessibilityTitleBar)
                Accessibility navigation title: \(titleFrame)
                Add in the accessibility navigation bar: \(addFrame)
                """)
            geometry.name = "End geometry in points"
            geometry.lifetime = .keepAlways
            add(geometry)
        }
        end.tap()
        let outcomes = app.staticTexts.matching(identifier: "study.notice")
        XCTAssertEqual(outcomes.count, 1, "Today must expose exactly one End outcome")
        try expectLabel(outcomes.firstMatch, contains: "No fast exists or was changed", in: app)
    }

    func testLargestTextEndAccommodatesADoubledLabel() throws {
        let app = XCUIApplication()
        defer { app.terminate() }
        let textSize = ["-UIPreferredContentSizeCategoryName", "UICTContentSizeCategoryAccessibilityXXXL"]
        let end = app.buttons["today.endSample"]
        let largestLayout = app.staticTexts.matching(NSPredicate(format: "identifier IN %@", [
            "study.layout.accessibility5", "study.layout.accessibility5.dark",
        ])).firstMatch
        let banner = node(app, "study.banner")

        app.launchArguments = textSize
        app.launch()
        try tap(app.buttons["layout.provisionalA"], in: app)
        XCTAssertTrue(largestLayout.waitForExistence(timeout: 5))
        XCTAssertTrue(end.waitForExistence(timeout: 5))
        let originalHeight = end.frame.height
        XCTAssertGreaterThanOrEqual(originalHeight, 44)
        app.terminate()

        app.launchArguments = textSize + ["-NSDoubleLocalizedStrings", "YES"]
        app.launch()
        try tap(app.buttons["layout.provisionalA"], in: app)
        XCTAssertTrue(largestLayout.waitForExistence(timeout: 5))
        XCTAssertTrue(end.waitForExistence(timeout: 5))
        XCTAssertTrue(banner.waitForExistence(timeout: 5))
        XCTAssertTrue(banner.label.contains("no health data or guidance"))
        XCTAssertEqual(end.label, "End sample fast End sample fast")

        let window = app.windows.firstMatch.frame
        let top = max(window.minY, app.navigationBars["Today"].frame.maxY)
        let bottom = min(window.maxY, app.tabBars.firstMatch.frame.minY)
        let viewport = CGRect(x: window.minX, y: top, width: window.width, height: bottom - top)
        let endFrame = end.frame
        XCTAssertGreaterThan(endFrame.height, originalHeight, "The doubled label must have room to wrap")
        XCTAssertGreaterThanOrEqual(endFrame.width, 44)
        XCTAssertTrue(viewport.contains(endFrame), "End must fit within the viewport at largest text with a doubled label")
        XCTAssertTrue(end.isHittable)
        let screenshot = XCTAttachment(screenshot: app.screenshot())
        screenshot.name = "Largest text with doubled End label"
        screenshot.lifetime = .keepAlways
        add(screenshot)
        let geometry = XCTAttachment(string: """
            Original End height: \(originalHeight)
            Doubled End frame: \(endFrame)
            Visible viewport: \(viewport)
            """)
        geometry.name = "Doubled End geometry in points"
        geometry.lifetime = .keepAlways
        add(geometry)

        end.tap()
        let outcomes = app.staticTexts.matching(identifier: "study.notice")
        XCTAssertEqual(outcomes.count, 1, "Today must expose one End outcome")
        try expectLabel(outcomes.firstMatch, contains: "No fast exists or was changed", in: app)
    }

    func testGlobalAddPreservesDraftAcrossSupportedTabReturn() {
        let app = XCUIApplication()
        app.launch()
        app.buttons["layout.provisionalA"].tap()
        app.tabBars.buttons["Explore"].tap()
        app.buttons["global.add"].tap()
        app.buttons["add.food"].tap()
        let field = node(app, "editor.text")
        XCTAssertTrue(field.waitForExistence(timeout: 5))
        field.tap()
        field.typeText("synthetic navigation text")
        app.buttons["editor.keep"].tap()
        app.tabBars.buttons["Me"].tap()
        app.buttons["global.add"].tap()
        app.buttons["add.food"].tap()
        XCTAssertEqual(field.value as? String, "synthetic navigation text")
    }

    func testGlobalAddRespondsAcrossIts44PointTarget() throws {
        let app = try launchFreshStudy()
        defer { app.terminate() }
        let window = app.windows.firstMatch
        let origin = window.coordinate(withNormalizedOffset: .zero)
        let addButton = app.buttons["global.add"]
        let chooser = app.buttons["add.food"]
        let sheetNotice = node(app, "sheet.notice")
        let layout = app.staticTexts.matching(NSPredicate(format: "identifier BEGINSWITH %@", "study.layout")).firstMatch
        let radius: CGFloat = 22
        // CGRect contains the minimum edges and excludes the maximum edges.
        let upperSample = radius - 0.25
        let offsets = [
            CGVector(dx: -radius, dy: 0), CGVector(dx: upperSample, dy: 0),
            CGVector(dx: 0, dy: -radius), CGVector(dx: 0, dy: upperSample),
        ]
        XCTAssertTrue(layout.waitForExistence(timeout: 5))
        let layoutID = layout.identifier

        for title in ["Today", "Explore", "Me", "Meds"] {
            if title == "Meds" {
                try tap(app.buttons["me.settings"], in: app)
                try tapMedicationMode(in: app)
            }
            let tab = app.tabBars.buttons[title]
            try tap(tab, in: app)
            let navigationBar = app.navigationBars[title]
            XCTAssertTrue(navigationBar.waitForExistence(timeout: 5))
            XCTAssertTrue(tab.isSelected)
            guard addButton.waitForExistence(timeout: 5) else {
                try reportUnavailable(addButton, in: app)
                return
            }
            XCTAssertTrue(addButton.isHittable)
            XCTAssertEqual(addButton.label, "Add")
            let frame = addButton.frame
            let viewport = window.frame
            let target = CGRect(x: frame.midX - radius, y: frame.midY - radius, width: radius * 2, height: radius * 2)
            XCTAssertTrue(viewport.contains(target), "\(title) Add hit area must fit in \(viewport)")
            let geometry = XCTAttachment(string: """
                Layout: \(layoutID)
                \(title) Add frame: \(frame)
                Window: \(viewport)
                Tap center offsets: \(offsets)
                """)
            geometry.name = "\(title) Add target in screen points"
            geometry.lifetime = .keepAlways
            add(geometry)

            for offset in offsets {
                guard !chooser.exists, !sheetNotice.exists, addButton.isHittable else {
                    XCTFail("\(title) must be ready with the Add chooser closed before tapping \(offset)")
                    throw MissingControl.unavailable
                }
                origin.withOffset(CGVector(
                    dx: frame.midX - viewport.minX + offset.dx,
                    dy: frame.midY - viewport.minY + offset.dy
                )).tap()
                let opened = chooser.exists || chooser.waitForExistence(timeout: 3)
                XCTAssertTrue(opened, "\(title) Add at offset \(offset) should open the chooser from \(frame)")
                if opened {
                    try tap(app.buttons["Cancel"], in: app)
                    XCTAssertTrue(chooser.waitForNonExistence(timeout: 5))
                    XCTAssertTrue(!sheetNotice.exists || sheetNotice.waitForNonExistence(timeout: 5))
                }
                XCTAssertTrue(addButton.isHittable)
                XCTAssertTrue(tab.isSelected)
                XCTAssertTrue(navigationBar.exists)
            }
        }
    }

    func testFoodAndMedicationEditorsIdentifyTheirDrafts() throws {
        let app = try launchFreshStudy()
        defer { finishStudy(app) }
        try resetStudy(app)

        try tap(app.buttons["today.food"], in: app)
        let food = app.staticTexts["Synthetic food draft"]
        let meds = app.staticTexts["Synthetic Meds draft"]
        let foodVisible = food.waitForExistence(timeout: 5)
        XCTAssertTrue(foodVisible, "The food editor must identify its draft as food")
        XCTAssertFalse(meds.exists, "The food editor must not display the Meds heading")
        if foodVisible { try reveal(food, in: app); XCTAssertTrue(food.isHittable) }
        let foodField = node(app, "editor.text")
        try tap(foodField, in: app)
        foodField.typeText("synthetic food")
        try tap(app.buttons["editor.keep"], in: app)

        let medsField = try openMedicationEditor(app)
        let medsVisible = meds.waitForExistence(timeout: 5)
        XCTAssertTrue(medsVisible, "The Meds editor must identify its draft as Meds")
        XCTAssertFalse(food.exists, "The Meds editor must not display the food heading")
        if medsVisible { try reveal(meds, in: app); XCTAssertTrue(meds.isHittable) }
        try tap(medsField, in: app)
        medsField.typeText("synthetic Meds")
        try tap(app.buttons["editor.endSample"], in: app)
    }

    func testFoodDraftStatusDistinguishesRetainedAndSessionSaved() throws {
        let app = try launchFreshStudy()
        defer { finishStudy(app) }
        try resetStudy(app)
        let retained = app.staticTexts["Food study draft retained in this process."]
        let saved = app.staticTexts["Food study draft saved for this session only."]

        try tap(app.buttons["today.food"], in: app)
        let field = node(app, "editor.text")
        try tap(field, in: app)
        field.typeText("synthetic food status")
        try tap(app.buttons["editor.keep"], in: app)
        let retainedAfterEdit = retained.waitForExistence(timeout: 5)
        XCTAssertTrue(retainedAfterEdit, "An edited food draft kept in memory must show the retained status")
        XCTAssertFalse(saved.exists, "An unsaved edit must not appear saved for the session")
        if retainedAfterEdit { try reveal(retained, in: app); XCTAssertTrue(retained.isHittable) }

        try tap(app.buttons["today.food"], in: app)
        XCTAssertEqual(field.value as? String, "synthetic food status")
        try tap(app.buttons["editor.saveSession"], in: app)
        let savedAfterSave = saved.waitForExistence(timeout: 5)
        XCTAssertTrue(savedAfterSave, "A session-saved food draft must show the saved status")
        XCTAssertFalse(retained.exists, "A saved draft must not appear as an unsaved retained edit")
        if savedAfterSave { try reveal(saved, in: app); XCTAssertTrue(saved.isHittable) }

        try tap(app.buttons["today.food"], in: app)
        XCTAssertEqual(field.value as? String, "synthetic food status")
        try tap(field, in: app)
        field.typeText(" edited")
        try tap(app.buttons["editor.keep"], in: app)
        let retainedAfterSecondEdit = retained.waitForExistence(timeout: 5)
        XCTAssertTrue(retainedAfterSecondEdit, "Editing a saved draft must restore the retained status")
        XCTAssertFalse(saved.exists, "A new unsaved edit must not keep the saved status")
        if retainedAfterSecondEdit { try reveal(retained, in: app); XCTAssertTrue(retained.isHittable) }
    }

    func testHiddenMedicationLinkDoesNotEnableTab() throws {
        let app = try launchFreshStudy()
        let field = node(app, "study.linkInput")
        try tap(app.buttons["study.clearLink"], in: app)
        try tap(field, in: app)
        field.typeText("prototype-nav://open/meds")
        XCTAssertEqual(field.value as? String, "prototype-nav://open/meds")
        field.typeText("\n")
        XCTAssertTrue(app.switches["settings.medsMode"].waitForExistence(timeout: 5))
        XCTAssertFalse(app.tabBars.buttons["Meds"].exists)
    }

    func testSubmittingUnsupportedStudyLinkReleasesTheKeyboard() throws {
        let app = try launchFreshStudy()
        defer { app.terminate() }
        let field = node(app, "study.linkInput")
        try tap(app.buttons["study.clearLink"], in: app)
        try tap(field, in: app, requireScrollInterior: true)
        field.typeText("prototype-nav://open/unknown-study-route")
        let keyboard = app.keyboards.firstMatch
        XCTAssertTrue(keyboard.waitForExistence(timeout: 5), "Typing the link must activate the keyboard")
        try tap(keyboard.buttons["Go"], in: app)
        XCTAssertTrue(keyboard.waitForNonExistence(timeout: 5), "Submitting a study link must release text focus")
        XCTAssertTrue(app.tabBars.buttons["Today"].isSelected, "An unsupported study link must stay on Today")
        try expectLabel(node(app, "study.notice"), contains: "Unsupported study link", in: app)
    }

    func testColdOSLinkWaitsForExplicitLayoutChoice() throws {
        let app = XCUIApplication()
        app.launch()
        XCTAssertTrue(app.buttons["layout.provisionalA"].waitForExistence(timeout: 5))
        app.terminate()
        XCTAssertTrue(app.wait(for: .notRunning, timeout: 5))
        try openStudyURL("history")
        let layout = app.buttons["layout.provisionalA"]
        XCTAssertTrue(app.staticTexts["layout.pendingLink"].waitForExistence(timeout: 5))
        XCTAssertFalse(app.tabBars.firstMatch.exists)
        try tap(layout, in: app)
        XCTAssertTrue(app.navigationBars["History"].waitForExistence(timeout: 5))
        XCTAssertTrue(app.tabBars.buttons["Me"].isSelected)
        XCTAssertFalse(app.tabBars.buttons["Meds"].exists)
    }

    func testWarmOSLinkResolvesTheOpenDraftBeforeRouting() throws {
        let app = try launchFreshStudy()
        try tap(app.buttons["global.add"], in: app)
        try tap(app.buttons["add.food"], in: app)
        let field = node(app, "editor.text")
        try tap(field, in: app)
        field.typeText("warm draft")

        let review = app.alerts["Resolve synthetic food draft"].firstMatch
        try openStudyURL("meds?enable=1")
        let rejected = XCTNSPredicateExpectation(
            predicate: NSPredicate(format: "label CONTAINS %@", "Unsupported study link"),
            object: node(app, "sheet.notice")
        )
        XCTAssertEqual(XCTWaiter.wait(for: [rejected], timeout: 5), .completed)
        XCTAssertEqual(field.value as? String, "warm draft")
        XCTAssertFalse(review.exists)
        try openStudyURL("history")
        try tap(review.buttons["Cancel"], in: app)
        XCTAssertTrue(review.waitForNonExistence(timeout: 5))
        XCTAssertEqual(field.value as? String, "warm draft")
        XCTAssertTrue(app.keyboards.firstMatch.waitForExistence(timeout: 5))
        app.typeText(" kept")
        XCTAssertEqual(field.value as? String, "warm draft kept")

        try openStudyURL("history")
        try tap(review.buttons["Save for study session only"], in: app)
        XCTAssertTrue(app.navigationBars["History"].waitForExistence(timeout: 5))
        XCTAssertTrue(app.tabBars.buttons["Me"].isSelected)
        try tap(app.tabBars.buttons["Today"], in: app)
        try tap(app.buttons["today.food"], in: app)
        XCTAssertEqual(field.value as? String, "warm draft kept")
    }

#if DEBUG && targetEnvironment(simulator)
    func testRootFocusRequestsFollowTheSheetAndReviewLifecycle() throws {
        let app = XCUIApplication()
        app.launchEnvironment["NAVIGATION_STUDY_TEST_ROOT_FOCUS"] = "1"
        app.launch()
        defer { app.terminate() }
        try tap(app.buttons["layout.provisionalA"], in: app)

        let caption = app.staticTexts.matching(NSPredicate(format: "identifier BEGINSWITH %@", "study.layout")).firstMatch
        let addButton = app.buttons["global.add"]
        let chooser = app.buttons["add.food"]
        try tap(app.tabBars.buttons["Explore"], in: app)
        XCTAssertTrue(app.navigationBars["Explore"].waitForExistence(timeout: 5))
        let beforeChooser = focusRequests(caption, endingWith: "explore)")

        try tap(addButton, in: app)
        XCTAssertTrue(chooser.waitForExistence(timeout: 5))
        try tap(app.buttons["Cancel"], in: app)
        XCTAssertTrue(chooser.waitForNonExistence(timeout: 5))
        XCTAssertTrue(app.tabBars.buttons["Explore"].isSelected)
        let afterChooser = focusRequests(caption, endingWith: "tabs: globalAdd")
        XCTAssertEqual(Array(afterChooser.dropFirst(beforeChooser.count)), ["sheet: released", "tabs: globalAdd"],
                       "Add must release root focus while the chooser is open and request Add after dismissal")

        try tap(addButton, in: app)
        try tap(chooser, in: app)
        let field = node(app, "editor.text")
        try tap(field, in: app)
        field.typeText("synthetic focus draft")
        try openStudyURL("history")
        let review = app.alerts["Resolve synthetic food draft"].firstMatch
        try tap(review.buttons["Cancel"], in: app)
        XCTAssertTrue(review.waitForNonExistence(timeout: 5))
        XCTAssertTrue(app.keyboards.firstMatch.waitForExistence(timeout: 5))
        app.typeText(" kept")
        XCTAssertEqual(field.value as? String, "synthetic focus draft kept")

        try tap(app.buttons["editor.endSample"], in: app)
        XCTAssertTrue(field.waitForNonExistence(timeout: 5))
        XCTAssertTrue(app.tabBars.buttons["Today"].isSelected)
        let afterEnd = focusRequests(caption, endingWith: "tabs: todayEnd")
        let editorRequests = afterEnd.dropFirst(afterChooser.count)
        XCTAssertEqual(Array(editorRequests.prefix(2)), ["sheet: released", "sheet review: released"],
                       "The editor and its review must release root focus while the sheet stays open")
        XCTAssertTrue(editorRequests.dropFirst(2).allSatisfy { $0 == "tabs: todayEnd" },
                      "After End, root focus requests must target Today End")

        try tap(app.buttons["today.food"], in: app)
        XCTAssertTrue(field.waitForExistence(timeout: 5))
        XCTAssertEqual(field.value as? String, "synthetic focus draft kept")
        try tap(app.buttons["editor.keep"], in: app)
    }

    private func focusRequests(_ caption: XCUIElement, endingWith request: String) -> [String] {
        let expectation = XCTNSPredicateExpectation(predicate: NSPredicate(format: "value ENDSWITH %@", request),
                                                     object: caption)
        let result = XCTWaiter.wait(for: [expectation], timeout: 5)
        let actual = caption.value as? String ?? ""
        let trace = XCTAttachment(string: actual)
        trace.name = "Root focus requests through \(request)"
        trace.lifetime = .keepAlways
        add(trace)
        XCTAssertEqual(result, .completed, "Expected the actual root focus requests to end with \(request). Seen: \(actual)")
        return actual.components(separatedBy: " | ").filter { !$0.isEmpty }
    }
#endif

    func testOSLinksRejectMutationParametersAndRecordIDs() throws {
        let app = try launchFreshStudy()
        try openStudyURL("history")
        XCTAssertTrue(app.navigationBars["History"].waitForExistence(timeout: 5))
        let notice = node(app, "study.notice")

        for invalidPath in ["meds?enable=1", "history/sample-old-id"] {
            try tap(app.tabBars.buttons["Today"], in: app)
            try tap(app.tabBars.buttons["Me"], in: app)
            XCTAssertTrue(app.navigationBars["History"].waitForExistence(timeout: 5))
            try expectLabel(notice, contains: "Synthetic interaction state only", in: app)
            try openStudyURL(invalidPath)
            try expectLabel(notice, contains: "Unsupported study link", in: app)
            XCTAssertTrue(app.navigationBars["History"].exists)
            XCTAssertFalse(app.tabBars.buttons["Meds"].exists)
        }
    }

    func testFoodDraftReviewExplainsFoodNavigationAndStorage() throws {
        let app = try launchFreshStudy()
        defer { finishStudy(app) }
        try resetStudy(app)
        try tap(app.buttons["today.food"], in: app, requireScrollInterior: true)
        let field = node(app, "editor.text")
        try tap(field, in: app)
        field.typeText("synthetic food draft")
        try openStudyURL("history")

        let review = app.alerts["Resolve synthetic food draft"].firstMatch
        XCTAssertTrue(review.waitForExistence(timeout: 5))
        let expected = "Choose what happens to the synthetic food draft before navigation or mode removal. Nothing is saved to a health record or disk."
        let wrong = "Choose what happens to the retained synthetic Meds draft before mode removal. Nothing is saved to a health record or disk."
        XCTAssertTrue(review.staticTexts[expected].waitForExistence(timeout: 5), "Food draft review must explain the food draft and storage boundary")
        XCTAssertFalse(review.staticTexts[wrong].exists, "Food draft review must not present Meds-specific copy")
        try tapDraftReviewAction("Cancel", in: review, app: app)
        XCTAssertTrue(review.waitForNonExistence(timeout: 5), "Cancel must close the Food draft review")
        XCTAssertEqual(field.value as? String, "synthetic food draft")
        try tap(app.buttons["editor.endSample"], in: app)
    }

    func testMedicationDraftReviewExplainsMedsRemovalAndStorage() throws {
        let app = try launchFreshStudy()
        defer { finishStudy(app) }
        try resetStudy(app)
        let field = try openMedicationEditor(app)
        field.typeText("synthetic Meds draft")
        let review = try requestMedicationRemoval(app)
        XCTAssertTrue(review.waitForExistence(timeout: 5))
        let expected = "Choose what happens to the retained synthetic Meds draft before mode removal. Nothing is saved to a health record or disk."
        let wrong = "Choose what happens to the synthetic food draft before navigation or mode removal. Nothing is saved to a health record or disk."
        XCTAssertTrue(review.staticTexts[expected].waitForExistence(timeout: 5), "Meds draft review must explain Meds removal and the storage boundary")
        XCTAssertFalse(review.staticTexts[wrong].exists, "Meds draft review must not present food-specific copy")
        try tap(review.buttons["Cancel"].firstMatch, in: app)
        XCTAssertEqual(field.value as? String, "synthetic Meds draft")
        try tap(app.buttons["editor.endSample"], in: app)
    }

    func testCancellingMedsRemovalReturnsKeyboardToTheExistingDraft() throws {
        let app = try launchFreshStudy()
        let field = try openMedicationEditor(app)
        let original = "original sample 731"
        field.typeText(original)
        XCTAssertEqual(field.value as? String, original)
        let review = try requestMedicationRemoval(app)
        try tapDraftReviewAction("Cancel", in: review, app: app)
        XCTAssertTrue(review.waitForNonExistence(timeout: 5))
        XCTAssertTrue(app.keyboards.firstMatch.waitForExistence(timeout: 5))
        app.typeText(" 902")
        XCTAssertEqual(field.value as? String, original + " 902")
        try tap(app.buttons["editor.keep"], in: app)
        XCTAssertTrue(app.tabBars.buttons["Meds"].exists)
    }

    func testSaveAndRemoveMedsPreservesDraftAndRestoresToday() throws {
        let app = try launchFreshStudy()
        try expectTabOrder(["Today", "Explore", "Me"], in: app)
        XCTAssertFalse(app.tabBars.buttons["Meds"].exists)
        let field = try openMedicationEditor(app)
        let sample = "save synthetic sample 427"
        field.typeText(sample)
        XCTAssertEqual(field.value as? String, sample)
        let review = try requestMedicationRemoval(app)
        try tapDraftReviewAction("Save for study session only", in: review, app: app)
        XCTAssertTrue(review.waitForNonExistence(timeout: 5))
        XCTAssertTrue(app.tabBars.buttons["Meds"].waitForNonExistence(timeout: 5))
        XCTAssertTrue(app.tabBars.buttons["Today"].isSelected)
        XCTAssertTrue(app.buttons["today.endSample"].isHittable)
        let reopened = try openMedicationEditor(app)
        XCTAssertEqual(reopened.value as? String, sample)
        try dismissEditorKeyboard(in: app)
        try tap(app.buttons["editor.keep"], in: app, requireScrollInterior: true)
        XCTAssertTrue(reopened.waitForNonExistence(timeout: 5), "Keeping the draft must dismiss its editor")
        XCTAssertTrue(app.tabBars.buttons["Meds"].wait(for: \.isHittable, toEqual: true, timeout: 5),
                      "The restored Meds tab must be usable after the editor closes")
        try expectTabOrder(["Today", "Explore", "Me", "Meds"], in: app)
    }

    func testDiscardAndRemoveMedsDropsOnlyUnsavedText() throws {
        let app = try launchFreshStudy()
        let field = try openMedicationEditor(app)
        field.typeText("saved synthetic text")
        let saveReview = try requestMedicationRemoval(app)
        try tap(saveReview.buttons["Save for study session only"].firstMatch, in: app)
        XCTAssertTrue(app.tabBars.buttons["Meds"].waitForNonExistence(timeout: 5))
        let edited = try openMedicationEditor(app)
        XCTAssertEqual(edited.value as? String, "saved synthetic text")
        edited.typeText(" unsaved edit")
        XCTAssertEqual(edited.value as? String, "saved synthetic text unsaved edit")
        let review = try requestMedicationRemoval(app)
        try tap(review.buttons["Discard changes"].firstMatch, in: app)
        XCTAssertTrue(review.waitForNonExistence(timeout: 5))
        XCTAssertTrue(app.tabBars.buttons["Meds"].waitForNonExistence(timeout: 5))
        XCTAssertTrue(app.tabBars.buttons["Today"].isSelected)
        let reopened = try openMedicationEditor(app)
        XCTAssertEqual(reopened.value as? String, "saved synthetic text")
    }

    func testAdaptationRequiresReviewAndKeepsCancelledEditAndDecline() throws {
        let app = try launchFreshStudy()
        defer { finishStudy(app) }
        try resetStudy(app)
        try openSection(app, id: "study.disruption", title: "A disrupted sample week", anchor: "study.adaptation.propose")
        try tap(app.buttons["Travel example"], in: app)
        try tap(app.buttons["study.adaptation.propose"], in: app)
        let previewState = node(app, "study.adaptation.state")
        try expectLabel(previewState, contains: "Ready for your review", in: app)
        try expectLabel(app.staticTexts["Today preview: Usual sample check-in"], contains: "Usual", in: app)
        try tap(app.buttons["Edit sample preview"], in: app)
        try selectMenu(app, control: menuControl(app, label: "Edit sample check-in"), option: "Simpler sample check-in")
        try tap(app.buttons["Cancel preview edit"], in: app)
        try expectLabel(app.staticTexts["After: Later sample check-in"], contains: "Later", in: app)
        try tap(app.buttons["Shift example"], in: app, requireScrollInterior: true)
        try expectLabel(previewState, contains: "Circumstances changed", in: app)
        try tap(app.buttons["study.adaptation.accept"], in: app, requireScrollInterior: true)
        try expectLabel(previewState, contains: "Circumstances changed", in: app)
        try expectLabel(node(app, "study.flowOutcome"), contains: "outdated or unavailable", in: app)
        try tap(app.buttons["study.adaptation.propose"], in: app)
        try tap(app.buttons["study.adaptation.decline"], in: app)
        try expectLabel(previewState, contains: "Declined; no change applied", in: app)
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

    func testReturnRequiresVoluntarySmallStepBeforeOpeningFoodDraft() throws {
        let app = try launchFreshStudy()
        defer { finishStudy(app) }
        try resetStudy(app)
        try openSection(app, id: "study.comeback", title: "Return or continue a sample break", anchor: "study.receipt.status")

        let previewTitles = ["Today preview", "Reminder preview · nothing scheduled", "Coach preview · no model or advice"]
        for title in previewTitles {
            XCTAssertTrue(app.staticTexts["\(title): return card offered"].exists,
                          "\(title) must show that a return is offered before a choice")
        }

        try tap(app.buttons["study.comeback.break"], in: app, requireScrollInterior: true)
        let continuedBreak = app.staticTexts["Continue a sample break; restrictive prompts stay hidden"]
        try reveal(continuedBreak, in: app)
        let food = app.buttons["Try the existing sample food draft"]
        XCTAssertFalse(food.exists, "Continuing a break must not offer the small-step food action")
        for title in previewTitles {
            XCTAssertTrue(app.staticTexts["\(title): return card not repeated"].exists,
                          "\(title) must stop offering the card after a choice")
        }

        try tap(app.buttons["Voluntarily choose one small step instead"], in: app, requireScrollInterior: true)
        try reveal(app.staticTexts["One small sample action chosen"], in: app)
        try tap(food, in: app, requireScrollInterior: true)
        XCTAssertTrue(app.staticTexts["Synthetic food draft"].waitForExistence(timeout: 5))
        XCTAssertTrue(node(app, "editor.text").exists)
        try tap(app.buttons["editor.keep"], in: app)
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
        let activeCardReview = app.staticTexts[
            "An illustrative active-fast card is present. Changing a preference does not end it."
        ]
        let endedCardReview = app.staticTexts["The End navigation task remains available."]
        XCTAssertTrue(activeCardReview.waitForExistence(timeout: 5), "Review must say the active card is retained")
        XCTAssertFalse(endedCardReview.exists)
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
        try openSection(app, id: "study.experience", title: "Choose a sample experience", anchor: "study.experience.choice")
        try selectMenu(app, control: node(app, "study.experience.choice"), option: "Maintenance preference · no calculated prescription")
        XCTAssertTrue(endedCardReview.waitForExistence(timeout: 5), "Draft review after End must show the available End route")
        XCTAssertFalse(activeCardReview.exists, "A preference review after End must not announce an active card")
        try tap(app.buttons["study.experience.cancel"], in: app)
        try tap(app.buttons["today.food"], in: app)
        XCTAssertTrue(field.waitForExistence(timeout: 5))
        XCTAssertEqual(field.value as? String, "synthetic native retained draft")
        try tap(app.buttons["editor.endSample"], in: app)
    }

    func testKnownZeroPickerShowsRecordedValue() throws {
        let app = try launchFreshStudy()
        defer { finishStudy(app) }
        try resetStudy(app)
        let choiceID = "study.status.choice"
        try openSection(app, id: "study.dataStatus", title: "Understand sample data status", anchor: choiceID)
        let explanation = node(app, "study.status.explanation")
        try expectLabel(explanation, contains: "Missing is not measured zero or proof of denied permission", in: app)
        try selectMenu(app, control: node(app, choiceID), option: "Explicit known zero")
        try expectLabel(explanation, contains: "explicitly recorded synthetic count of 0", in: app)
    }

    func testDataStatusSeparatesMissingZeroQueueAndAcknowledgment() throws {
        let app = try launchFreshStudy()
        defer { finishStudy(app) }
        try resetStudy(app)
        let sectionID = "study.dataStatus"
        let sectionTitle = "Understand sample data status"
        let choiceID = "study.status.choice"
        try openSection(app, id: sectionID, title: sectionTitle, anchor: choiceID)
        let choice = node(app, choiceID)
        let explanation = node(app, "study.status.explanation")
        try expectLabel(explanation, contains: "Missing is not measured zero or proof of denied permission", in: app)
        try selectMenu(app, control: choice, option: "Explicit known zero")
        try expectLabel(explanation, contains: "explicitly recorded synthetic count of 0", in: app)
        try selectMenu(app, control: choice, option: "Pending")
        try expectLabel(explanation, contains: "Queued does not mean acknowledged", in: app)
        try tap(app.buttons["Explain this example's recovery route"], in: app, requireScrollInterior: true)
        try expectLabel(node(app, "study.status.recovery"), contains: "does not deliver it or manufacture acknowledgment", in: app)
        try expectLabel(explanation, contains: "Queued does not mean acknowledged", in: app)
        try selectMenu(app, control: choice, option: "Acknowledged")
        try expectLabel(explanation, contains: "no server connection exists", in: app)
        try selectMenu(app, control: choice, option: "Unavailable")
        try expectLabel(explanation, contains: "Value and permission conclusion remain unknown", in: app)
        try closeSection(app, id: sectionID, title: sectionTitle, anchor: choiceID)
    }

    func testExploreAndMeShowTheSameOriginalStudyAttempt() throws {
        let app = try launchFreshStudy()
        defer { finishStudy(app) }
        try resetStudy(app)
        try tap(app.tabBars.buttons["Explore"], in: app)
        try tap(app.buttons["Discover sample challenges"], in: app, requireScrollInterior: true)
        XCTAssertTrue(app.navigationBars["Challenge discovery"].waitForExistence(timeout: 5))
        try tap(app.buttons["Inspect active sample in Me"], in: app, requireScrollInterior: true)
        try expectLabel(node(app, "study.challenge.attempt"), contains: "STUDY-ATTEMPT-A", in: app)
        let firstIdentity = node(app, "study.challenge.attempt").label
        try tap(app.navigationBars.buttons["Profile"], in: app)
        try tap(app.navigationBars.buttons["Me"], in: app)
        try tap(app.buttons["Active sample challenges"], in: app, requireScrollInterior: true)
        try expectLabel(node(app, "study.challenge.attempt"), contains: "STUDY-ATTEMPT-A", in: app)
        XCTAssertEqual(node(app, "study.challenge.attempt").label, firstIdentity)
    }

    func testIdentityReviewCancelAndEndPreserveDraftModeAndPrivateStack() throws {
        let app = try launchFreshStudy()
        defer { finishStudy(app) }
        try resetStudy(app)
        try tap(app.tabBars.buttons["Me"], in: app)
        try tap(app.buttons["me.settings"], in: app)
        try tapMedicationMode(in: app)
        try tap(app.buttons["Return to Today / End task"], in: app)
        try tap(app.buttons["today.food"], in: app)
        let field = node(app, "editor.text")
        try tap(field, in: app)
        field.typeText("synthetic clear-review draft")
        try tap(app.buttons["editor.keep"], in: app)
        try tapStudyIdentityClear(in: app)
        try tapIdentityAction("study.identity.cancel", in: app)
        XCTAssertTrue(app.tabBars.buttons["Meds"].exists)
        try tap(app.buttons["today.food"], in: app, requireScrollInterior: true)
        try reveal(field, in: app)
        XCTAssertEqual(field.value as? String, "synthetic clear-review draft")
        try tap(app.buttons["editor.keep"], in: app)
        try tap(app.tabBars.buttons["Me"], in: app)
        XCTAssertTrue(app.switches["settings.medsMode"].waitForExistence(timeout: 5), "Cancel must retain the private Settings stack")
        try tap(app.buttons["Return to Today / End task"], in: app)
        try openSection(app, id: "study.comeback", title: "Return or continue a sample break", anchor: "study.receipt.status")
        try tap(app.buttons["study.identity.reviewFromReturn"], in: app)
        try tapIdentityAction("study.identity.end", in: app)
        XCTAssertTrue(app.tabBars.buttons["Meds"].exists, "End inside the review must not reset identity/mode")
        try tap(app.buttons["today.food"], in: app, requireScrollInterior: true)
        try reveal(field, in: app)
        XCTAssertEqual(field.value as? String, "synthetic clear-review draft")
        try tap(app.buttons["editor.keep"], in: app)
        try resetStudy(app)
        XCTAssertFalse(app.tabBars.buttons["Meds"].exists)
        try tap(app.buttons["today.food"], in: app)
        XCTAssertTrue(field.waitForExistence(timeout: 5))
        XCTAssertNotEqual(field.value as? String, "synthetic clear-review draft", "Confirmed study clear must not restore the previous draft")
        try tap(app.buttons["editor.endSample"], in: app)
    }

    func testConfirmedIdentityClearAllowsSubsequentStudyLinkAndReview() throws {
        let app = try launchFreshStudy()
        defer { finishStudy(app) }
        try resetStudy(app)
        try tap(app.buttons["today.food"], in: app)
        let field = node(app, "editor.text")
        try tap(field, in: app)
        field.typeText("synthetic before clear")
        try tap(app.buttons["editor.keep"], in: app)

        try tapStudyIdentityClear(in: app)
        try tapIdentityAction("study.identity.confirm", in: app)
        try openStudyURL("history")
        XCTAssertTrue(app.navigationBars["History"].waitForExistence(timeout: 5),
                      "After confirming a clear, a supported study link must reach History")
        XCTAssertTrue(app.tabBars.buttons["Me"].isSelected)

        try tap(app.tabBars.buttons["Today"], in: app)
        try tap(app.buttons["today.food"], in: app)
        try reveal(field, in: app)
        XCTAssertNotEqual(field.value as? String, "synthetic before clear", "The cleared draft must not return")
        try tap(app.buttons["editor.keep"], in: app)
        try tapStudyIdentityClear(in: app)
        try tapIdentityAction("study.identity.cancel", in: app)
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

    private func openStudyURL(_ suffix: String) throws {
        let url = try XCTUnwrap(URL(string: "prototype-nav://open/\(suffix)"))
        XCUIDevice.shared.system.open(url)
    }

    private func resetStudy(_ app: XCUIApplication) throws {
        if app.buttons["editor.endSample"].exists {
            try tap(app.buttons["editor.endSample"], in: app)
        }
        try tap(app.tabBars.buttons["Today"], in: app)
        let sectionID = "study.comeback"
        let sectionTitle = "Return or continue a sample break"
        let statusID = "study.receipt.status"
        let receiptStatus = node(app, statusID)
        if receiptStatus.exists {
            try closeSection(app, id: sectionID, title: sectionTitle, anchor: statusID)
        }
        try tapStudyIdentityClear(in: app)
        try tapIdentityAction("study.identity.confirm", in: app)
        try openSection(app, id: sectionID, title: sectionTitle, anchor: statusID)
        try expectLabel(receiptStatus, contains: "reset confirmed", in: app)
        try closeSection(app, id: sectionID, title: sectionTitle, anchor: statusID)
    }

    private func closeSection(_ app: XCUIApplication, id: String, title: String, anchor: String) throws {
        let button = disclosure(app, id: id, title: title)
        try reveal(button, in: app, requireScrollInterior: true)
        try waitForStableDisclosure(button)
        button.tap()
        guard node(app, anchor).waitForNonExistence(timeout: 5) else {
            XCTFail("The \(title) section still exposes \(anchor) after closing")
            throw MissingControl.unavailable
        }
    }

    private func finishStudy(_ app: XCUIApplication) {
        do { try resetStudy(app) }
        catch { XCTFail("Visible study-only receipt cleanup did not confirm reset") }
        app.terminate()
    }

    private func node(_ app: XCUIApplication, _ identifier: String) -> XCUIElement {
        app.descendants(matching: .any).matching(identifier: identifier).firstMatch
    }

    private func expectTabOrder(_ titles: [String], in app: XCUIApplication) throws {
        let visibleTabs = app.tabBars.firstMatch.buttons.allElementsBoundByIndex.filter(\.isHittable)
        XCTAssertEqual(visibleTabs.count, titles.count, "Unexpected number of visible tabs")
        var previousX = -CGFloat.infinity
        for title in titles {
            let tab = app.tabBars.buttons[title]
            guard tab.waitForExistence(timeout: 5) else {
                try reportUnavailable(tab, in: app)
                return
            }
            XCTAssertGreaterThan(tab.frame.midX, previousX, "Unexpected visual position for \(title)")
            previousX = tab.frame.midX
        }
    }

    private func openMedicationEditor(_ app: XCUIApplication) throws -> XCUIElement {
        try tap(app.tabBars.buttons["Me"], in: app)
        let mode = app.switches["settings.medsMode"]
        if !mode.exists {
            try tap(app.buttons["me.settings"], in: app)
        }
        try tapMedicationMode(in: app)
        try tap(app.tabBars.buttons["Meds"], in: app)
        try tap(app.buttons["meds.editor"], in: app)
        let field = node(app, "editor.text")
        try tap(field, in: app)
        return field
    }

    private func requestMedicationRemoval(_ app: XCUIApplication) throws -> XCUIElement {
        try dismissEditorKeyboard(in: app)
        try tap(disclosure(app, id: "editor.modeSettings", title: "Settings · optional Meds mode"), in: app)
        try tapMedicationMode(in: app)
        return app.alerts["Resolve synthetic Meds draft"].firstMatch
    }

    private func dismissEditorKeyboard(in app: XCUIApplication) throws {
        let keyboard = app.keyboards.firstMatch
        guard keyboard.exists else { return }
        let field = node(app, "editor.text")
        let editorScroll = app.scrollViews.containing(.any, identifier: "editor.text").firstMatch
        guard editorScroll.exists else {
            try reportUnavailable(editorScroll, in: app)
            return
        }
        let frame = editorScroll.frame
        let viewport = scrollGestureViewport(frame, in: app)
        let margin = viewport.maxX - field.frame.maxX
        guard !viewport.isEmpty, margin >= 8 else {
            try reportUnavailable(editorScroll, in: app)
            return
        }
        // Drag in the editor's margin. Starting on the field can open the text selection menu.
        let x = (viewport.maxX - margin / 2 - frame.minX) / frame.width
        let lower = (viewport.minY + viewport.height * 0.68 - frame.minY) / frame.height
        let upper = (viewport.minY + viewport.height * 0.28 - frame.minY) / frame.height
        let start = editorScroll.coordinate(withNormalizedOffset: CGVector(dx: x, dy: lower))
        let end = editorScroll.coordinate(withNormalizedOffset: CGVector(dx: x, dy: upper))
        start.press(forDuration: 0.05, thenDragTo: end)
        XCTAssertTrue(keyboard.waitForNonExistence(timeout: 5), "Scrolling the editor must dismiss its keyboard")
    }

    private func tapDraftReviewAction(_ label: String, in review: XCUIElement, app: XCUIApplication) throws {
        let action = review.buttons[label].firstMatch
        guard action.waitForExistence(timeout: 5) else {
            try reportUnavailable(action, in: app)
            return
        }
        // At the largest size, the system alert scrolls its text and actions separately.
        let actions = review.scrollViews.containing(.button, identifier: label).firstMatch
        if actions.exists {
            for _ in 0 ..< 8 {
                if !action.frame.isEmpty, action.isHittable { break }
                actions.swipeUp()
            }
        }
        guard !action.frame.isEmpty, action.isHittable else {
            try reportUnavailable(action, in: app)
            return
        }
        action.tap()
    }

    private func tapMedicationMode(in app: XCUIApplication) throws {
        let row = app.switches["settings.medsMode"]
        let control = row.switches.firstMatch
        try tap(control.exists ? control : row, in: app, requireScrollInterior: true)
    }

    private func tapIdentityAction(_ identifier: String, in app: XCUIApplication) throws {
        let review = app.sheets["Review synthetic identity clear"].firstMatch
        let buttons = review.buttons.matching(identifier: identifier)
        guard buttons.firstMatch.waitForExistence(timeout: 5),
              let action = buttons.allElementsBoundByIndex.reversed().first(where: \.isHittable)
        else {
            XCTFail("Expected hittable identity review action: \(identifier)")
            throw MissingControl.unavailable
        }
        action.tap()
        XCTAssertTrue(review.waitForNonExistence(timeout: 5), "Identity review must close after its action")
    }

    private func tapStudyIdentityClear(in app: XCUIApplication) throws {
        let identifier = "study.clearIdentity"
        let button = app.buttons[identifier]
        try reveal(button, in: app, minimumVisibleHeight: 44)
        let scroll = app.scrollViews.containing(.button, identifier: identifier).firstMatch
        let target = button.frame
        let visible = target.intersection(scrollGestureViewport(scroll.frame, in: app))
        guard visible.width >= 44, visible.height >= 44 else {
            try reportUnavailable(button, in: app)
            return
        }
        // At the largest size the label can be taller than the viewport.
        // Tap the part actually exposed between the two bars.
        let position = CGVector(dx: (visible.midX - target.minX) / target.width,
                                dy: (visible.midY - target.minY) / target.height)
        button.coordinate(withNormalizedOffset: position).tap()
    }

    private func disclosure(_ app: XCUIApplication, id: String, title: String) -> XCUIElement {
        app.buttons[id].exists ? app.buttons[id] : app.buttons[title]
    }

    private func openSection(_ app: XCUIApplication, id: String, title: String, anchor: String) throws {
        if !node(app, anchor).exists {
            let button = disclosure(app, id: id, title: title)
            try reveal(button, in: app, requireScrollInterior: true)
            try waitForStableDisclosure(button)
            button.tap()
        }
        try reveal(node(app, anchor), in: app)
    }

    private func waitForStableDisclosure(_ element: XCUIElement) throws {
        let deadline = ProcessInfo.processInfo.systemUptime + 5
        let tolerance: CGFloat = 0.25
        var reference: CGRect?
        var stableSince: TimeInterval?
        var samples = 0
        var trace: [String] = []

        while ProcessInfo.processInfo.systemUptime < deadline {
            let timestamp = ProcessInfo.processInfo.systemUptime
            let frame = element.frame
            let hittable = element.isHittable
            trace.append("\(timestamp): frame=\(frame), hittable=\(hittable)")
            let close = reference.map {
                abs($0.minX - frame.minX) <= tolerance && abs($0.minY - frame.minY) <= tolerance
                    && abs($0.width - frame.width) <= tolerance && abs($0.height - frame.height) <= tolerance
            } ?? false
            if hittable && !frame.isEmpty && close {
                samples += 1
                if samples >= 3, let stableSince, timestamp - stableSince >= 0.6 {
                    let attachment = XCTAttachment(string: trace.joined(separator: "\n"))
                    attachment.name = "Stable disclosure geometry"
                    attachment.lifetime = .keepAlways
                    add(attachment)
                    return
                }
            } else {
                reference = hittable && !frame.isEmpty ? frame : nil
                stableSince = reference == nil ? nil : timestamp
                samples = 0
            }
            RunLoop.current.run(until: Date(timeIntervalSinceNow: 0.1))
        }

        let attachment = XCTAttachment(string: trace.joined(separator: "\n"))
        attachment.name = "Unstable disclosure geometry"
        attachment.lifetime = .keepAlways
        add(attachment)
        XCTFail("Disclosure did not remain hittable and geometrically stable within five seconds: \(element)")
        throw MissingControl.unavailable
    }

    private func selectMenu(_ app: XCUIApplication, control: XCUIElement, option: String) throws {
        try reveal(control, in: app, requireScrollInterior: true)
        control.tap()
        let label = NSPredicate(format: "label == %@", option)
        let menu = app.collectionViews.firstMatch
        let options = app.descendants(matching: .any).matching(label)
        if menu.exists {
            let menuOptions = app.collectionViews.buttons.matching(label)
            if selectScrollableMenuOption(menuOptions, in: menu, app: app) { return }
            // A system menu can close during a drag. Reopen it once to retry the same choice.
            if !menu.exists {
                try tap(control, in: app, requireScrollInterior: true)
                if menu.waitForExistence(timeout: 5),
                   selectScrollableMenuOption(menuOptions, in: menu, app: app) { return }
            }
            try reportUnavailable(options.firstMatch, in: app)
            return
        }
        guard options.firstMatch.waitForExistence(timeout: 5),
              let selected = options.allElementsBoundByIndex.reversed().first(where: \.isHittable)
        else {
            try reportUnavailable(options.firstMatch, in: app)
            return
        }
        selected.tap()
    }

    private func selectScrollableMenuOption(_ options: XCUIElementQuery, in menu: XCUIElement,
                                            app: XCUIApplication) -> Bool {
        // The system picker starts near the current choice and only exposes nearby rows.
        // Search toward the beginning first, then traverse toward the end.
        let window = app.windows.firstMatch
        let origin = window.coordinate(withNormalizedOffset: .zero)
        for (startFraction, endFraction) in [(0.28, 0.68), (0.68, 0.28)] {
            for _ in 0 ..< 6 {
                guard menu.exists else { return false }
                if let selected = options.allElementsBoundByIndex.first(where: {
                    !$0.frame.isEmpty && $0.isHittable
                }) {
                    selected.tap()
                    return true
                }
                let windowFrame = window.frame
                let viewport = menu.frame.intersection(windowFrame)
                guard !viewport.isEmpty else { return false }
                // Use the stable window as the gesture reference even if the menu closes.
                let x = viewport.midX - windowFrame.minX
                let y = viewport.minY - windowFrame.minY
                let start = origin.withOffset(CGVector(dx: x, dy: y + viewport.height * startFraction))
                let end = origin.withOffset(CGVector(dx: x, dy: y + viewport.height * endFraction))
                start.press(forDuration: 0.05, thenDragTo: end, withVelocity: .default, thenHoldForDuration: 0)
            }
        }
        guard menu.exists, let selected = options.allElementsBoundByIndex.first(where: {
            !$0.frame.isEmpty && $0.isHittable
        }) else { return false }
        selected.tap()
        return true
    }

    private func menuControl(_ app: XCUIApplication, label: String) -> XCUIElement {
        let predicate = NSPredicate(format: "label BEGINSWITH %@", label)
        return app.buttons.matching(predicate).firstMatch
    }

    private func tap(_ element: XCUIElement, in app: XCUIApplication,
                     requireScrollInterior: Bool = false) throws {
        try reveal(element, in: app, requireScrollInterior: requireScrollInterior)
        element.tap()
    }

    private func reveal(_ element: XCUIElement, in app: XCUIApplication,
                        requireScrollInterior: Bool = false, minimumVisibleHeight: CGFloat? = nil) throws {
        guard element.exists || element.waitForExistence(timeout: 5) else {
            try reportUnavailable(element, in: app)
            return
        }
        // The largest text setting can span more than twenty visible pages.
        for _ in 0 ..< 36 {
            if !requireScrollInterior, minimumVisibleHeight == nil, !element.frame.isEmpty, element.isHittable {
                return
            }
            // SwiftUI can expose a zero-size scroll view while navigation settles.
            // Asking XCTest for its hit point fails before the view becomes visible.
            guard let scroll = app.scrollViews.allElementsBoundByIndex.first(where: {
                !$0.frame.isEmpty && $0.isHittable
            }) else {
                RunLoop.current.run(until: Date(timeIntervalSinceNow: 0.1))
                continue
            }
            // Keep both ends of the gesture in scrollable content.
            let scrollFrame = scroll.frame
            let viewport = scrollGestureViewport(scrollFrame, in: app)
            guard !viewport.isEmpty else { break }
            let target = element.frame
            if !target.isEmpty, element.isHittable {
                if let minimumVisibleHeight {
                    let visible = viewport.intersection(target)
                    if visible.width >= 44, visible.height >= minimumVisibleHeight { return }
                } else if viewport.contains(CGPoint(x: target.midX, y: target.midY)) {
                    return
                }
            }
            let upward = target.midY > viewport.midY
            let upper = (viewport.minY + viewport.height * 0.15 - scrollFrame.minY) / scrollFrame.height
            let lower = (viewport.maxY - viewport.height * 0.15 - scrollFrame.minY) / scrollFrame.height
            let start = scroll.coordinate(withNormalizedOffset: CGVector(dx: 0.85, dy: upward ? lower : upper))
            let end = scroll.coordinate(withNormalizedOffset: CGVector(dx: 0.85, dy: upward ? upper : lower))
            start.press(forDuration: 0.05, thenDragTo: end, withVelocity: .slow, thenHoldForDuration: 0)
        }
        try reportUnavailable(element, in: app)
    }

    private func scrollGestureViewport(_ scroll: CGRect, in app: XCUIApplication) -> CGRect {
        let window = scroll.intersection(app.windows.firstMatch.frame)
        guard !window.isEmpty else { return .zero }
        var top = window.minY
        for navigation in app.navigationBars.allElementsBoundByIndex {
            let frame = navigation.frame
            if frame.minY <= window.minY + 12, frame.maxY > top {
                top = frame.maxY
            }
        }
        var bottom = window.maxY
        for obstruction in [app.tabBars.firstMatch, app.keyboards.firstMatch] where obstruction.exists {
            let frame = obstruction.frame
            if frame.intersects(window) {
                bottom = min(bottom, frame.minY)
            }
        }

        let end = app.buttons["today.endSample"]
        if end.exists {
            let frame = end.frame
            // The pinned End still occupies space when XCTest reports it unhittable.
            if frame.minY <= top + 12, frame.maxY > top {
                top = frame.maxY
            }
        }
        return CGRect(x: window.minX, y: top, width: window.width, height: max(0, bottom - top))
            .insetBy(dx: 0, dy: 8)
    }

    private func reportUnavailable(_ element: XCUIElement, in app: XCUIApplication) throws {
        let hierarchy = XCTAttachment(string: app.debugDescription)
        hierarchy.name = "Study accessibility hierarchy for unavailable control"
        add(hierarchy)
        XCTFail("Expected visible study control was unavailable: \(element)")
        throw MissingControl.unavailable
    }

    private func expectLabel(_ element: XCUIElement, contains text: String, in app: XCUIApplication) throws {
        try reveal(element, in: app)
        let predicate = NSPredicate(format: "label CONTAINS %@", text)
        let expectation = XCTNSPredicateExpectation(predicate: predicate, object: element)
        XCTAssertEqual(XCTWaiter.wait(for: [expectation], timeout: 5), .completed)
    }
}
