import XCTest

extension NavigationStudyUITests {
    func testStockPresentationKeepsStudyActionsVisible() throws {
        let settings = XCUIApplication(bundleIdentifier: "com.apple.Preferences")
        settings.launch()
        try verifyMotionPreference(in: settings, reduced: false, mayChange: false)
        try verifyStudyWithAudioConfiguration("stock")
    }

    func testSilentPresentationKeepsStudyActionsVisible() throws {
        let settings = XCUIApplication(bundleIdentifier: "com.apple.Preferences")
        settings.launch()
        try verifyMotionPreference(in: settings, reduced: false, mayChange: false)
        do {
            try verifyMotionPreference(in: settings, reduced: true, mayChange: true)
            try verifyStudyWithAudioConfiguration("muted")
        } catch {
            try restoreSilentPreferences(in: settings)
            throw error
        }
        try restoreSilentPreferences(in: settings)
    }

    private func restoreSilentPreferences(in settings: XCUIApplication) throws {
        settings.activate()
        try verifyMotionPreference(in: settings, reduced: false, mayChange: true)
    }

    private func verifyMotionPreference(in settings: XCUIApplication, reduced: Bool, mayChange: Bool) throws {
        let navigation = settings.navigationBars
        if !navigation["Motion"].exists {
            if !navigation["Accessibility"].exists {
                if !navigation["Settings"].exists {
                    settings.terminate()
                    settings.launch()
                }
                try openAccessibilitySettings(settings)
            }
            try openSettingsRow("Motion", in: settings)
            try waitForSettingsPage("Motion", in: settings)
        }
        try checkMotionSwitch(in: settings, reduced: reduced, mayChange: mayChange)
    }

    private func checkMotionSwitch(in settings: XCUIApplication, reduced: Bool, mayChange: Bool) throws {
        let title = "Reduce Motion"
        let row = try revealSettingsElement(settings.switches["REDUCE_MOTION"], in: settings, title: title)
        let desired = reduced ? "1" : "0"
        guard let before = row.value as? String, ["0", "1"].contains(before) else {
            try failSettingsNavigation(title, in: settings)
            return
        }
        if before != desired {
            guard mayChange else {
                XCTFail("The stock Reduce Motion switch must already be off")
                throw MissingControl.unavailable
            }
            // Settings can consume the first tap while regaining the foreground.
            for _ in 0 ..< 3 {
                if row.value as? String == desired { break }
                let control = row.switches.firstMatch
                (control.exists ? control : row).tap()
                let changed = XCTNSPredicateExpectation(predicate: NSPredicate(format: "value == %@", desired), object: row)
                if XCTWaiter.wait(for: [changed], timeout: 2) == .completed { break }
            }
        }
        guard row.value as? String == desired else {
            try failSettingsNavigation(title, in: settings)
            return
        }
        let evidence = XCTAttachment(string: "\(title): \(before) → \(desired)")
        evidence.name = "Observed Settings switch"
        evidence.lifetime = .keepAlways
        add(evidence)
    }

    private func verifyStudyWithAudioConfiguration(_ name: String) throws {
        let app = XCUIApplication()
        app.launchEnvironment["P0_SILENT_PRESENTATION_CASE"] = name
        app.launch()
        defer { app.terminate() }
        try tap(app.buttons["layout.provisionalA"], in: app)

        try XCTContext.runActivity(named: "\(name) Today End and visible outcome") { _ in
            let end = app.buttons["today.endSample"]
            guard end.waitForExistence(timeout: 5), end.isHittable else {
                try reportUnavailable(end, in: app)
                return
            }
            XCTAssertEqual(end.label, "End sample fast")
            XCTAssertGreaterThanOrEqual(end.frame.width, 44)
            XCTAssertGreaterThanOrEqual(end.frame.height, 44)
            end.tap()
            try expectLabel(node(app, "study.notice"), contains: "No fast exists or was changed", in: app)
            retainSilentEvidence(app, name: "\(name) End result")
        }

        try XCTContext.runActivity(named: "\(name) Food draft correction and History") { _ in
            try tap(app.buttons["today.food"], in: app, requireScrollInterior: true)
            let draft = node(app, "editor.text")
            try tap(draft, in: app)
            draft.typeText("synthetic silent presentation draft")
            let review = app.alerts["Resolve synthetic food draft"].firstMatch
            try openStudyURL("history")
            let copy = "Choose what happens to the synthetic food draft before navigation or mode removal. Nothing is saved to a health record or disk."
            XCTAssertTrue(review.staticTexts[copy].waitForExistence(timeout: 5))
            retainSilentEvidence(app, name: "\(name) draft review")
            try tap(review.buttons["Cancel"], in: app)
            XCTAssertTrue(review.waitForNonExistence(timeout: 5))
            XCTAssertEqual(draft.value as? String, "synthetic silent presentation draft")
            XCTAssertTrue(app.keyboards.firstMatch.waitForExistence(timeout: 5))
            app.typeText(" kept")
            XCTAssertEqual(draft.value as? String, "synthetic silent presentation draft kept")

            try openStudyURL("history")
            try tap(review.buttons["Save for study session only"], in: app)
            XCTAssertTrue(app.navigationBars["History"].waitForExistence(timeout: 5))
            XCTAssertTrue(app.tabBars.buttons["Me"].isSelected)
            let unavailable = app.staticTexts["Navigation destination only. Records, learning content, charts and personalized guidance are unavailable in this study."]
            try reveal(unavailable, in: app)
            XCTAssertTrue(unavailable.isHittable)
            retainSilentEvidence(app, name: "\(name) History availability")
            try tap(app.buttons["Return to Today / End task"], in: app)
            XCTAssertTrue(app.tabBars.buttons["Today"].isSelected)
            try expectLabel(node(app, "study.notice"), contains: "No fast exists or was changed", in: app)

            try tap(app.buttons["today.food"], in: app)
            XCTAssertEqual(draft.value as? String, "synthetic silent presentation draft kept")
        }
    }

    private func retainSilentEvidence(_ app: XCUIApplication, name: String) {
        let screenshot = XCTAttachment(screenshot: app.screenshot())
        screenshot.name = name
        screenshot.lifetime = .keepAlways
        add(screenshot)
    }
}
