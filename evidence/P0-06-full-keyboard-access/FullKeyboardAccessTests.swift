import XCTest

extension NavigationStudyUITests {
    func testFullKeyboardAccessReachesAndActivatesEnd() throws {
        let settings = try enableSystemKeyboardAccess()
        let app = XCUIApplication()
        app.launch()
        do {
            try verifyKeyboardEnd(in: app)
        } catch {
            try restoreSystemKeyboardAccess(settings, after: app)
            throw error
        }
        try restoreSystemKeyboardAccess(settings, after: app)
    }

    func testKeyboardEventsCanOpenAStudyLayout() throws {
        let settings = try enableSystemKeyboardAccess()
        let app = XCUIApplication()
        app.launch()
        let layout = app.buttons["layout.provisionalA"]
        guard layout.waitForExistence(timeout: 5) else {
            try restoreSystemKeyboardAccess(settings, after: app)
            XCTFail("The visible study layout is required for the Tab and Space control")
            return
        }

        let end = app.buttons["today.endSample"]
        // Observe the route directly as a control for focus reporting.
        for _ in 0 ..< 8 {
            app.typeKey(XCUIKeyboardKey.tab.rawValue, modifierFlags: [])
            app.typeKey(XCUIKeyboardKey.space.rawValue, modifierFlags: [])
            if end.exists { break }
        }
        let opened = end.exists
        try restoreSystemKeyboardAccess(settings, after: app)
        XCTAssertTrue(opened, "Tab and Space must open a study layout")
    }

    private func enableSystemKeyboardAccess() throws -> XCUIApplication {
        let settings = XCUIApplication(bundleIdentifier: "com.apple.Preferences")
        settings.launch()
        try openSystemKeyboardAccess(settings)
        try checkAccessibilitySwitch("Full Keyboard Access", expected: false, mayChange: false, in: settings)
        try checkAccessibilitySwitch("Full Keyboard Access", expected: true, mayChange: true, in: settings)
        return settings
    }

    private func restoreSystemKeyboardAccess(_ settings: XCUIApplication, after app: XCUIApplication) throws {
        app.terminate()
        settings.activate()
        if !settings.navigationBars["Full Keyboard Access"].exists {
            try openSystemKeyboardAccess(settings)
        }
        try checkAccessibilitySwitch("Full Keyboard Access", expected: false, mayChange: true, in: settings)
    }

    private func openSystemKeyboardAccess(_ settings: XCUIApplication) throws {
        try openAccessibilitySettings(settings)
        try openSettingsRow("Keyboards & Typing", in: settings)
        try openSettingsRow("Full Keyboard Access", in: settings)
        try waitForSettingsPage("Full Keyboard Access", in: settings)
    }

    private func verifyKeyboardEnd(in app: XCUIApplication) throws {
        try reachWithTab(app.buttons["layout.provisionalA"], in: app)
        app.typeKey(XCUIKeyboardKey.space.rawValue, modifierFlags: [])
        XCTAssertTrue(app.staticTexts["Provisional A · order not verified"].waitForExistence(timeout: 5))

        let end = app.buttons["today.endSample"]
        try reachWithTab(end, in: app)
        XCTAssertEqual(end.label, "End sample fast")

        app.typeKey(XCUIKeyboardKey.tab.rawValue, modifierFlags: .shift)
        XCTAssertFalse(end.hasFocus, "Shift-Tab must move focus away from End")
        app.typeKey(XCUIKeyboardKey.tab.rawValue, modifierFlags: [])
        XCTAssertTrue(end.hasFocus, "Tab must return focus to End")

        let notice = node(app, "study.notice")
        let outcome = "No fast exists or was changed"
        XCTAssertFalse(notice.exists && notice.label.contains(outcome))
        app.typeKey(XCUIKeyboardKey.space.rawValue, modifierFlags: [])
        let activation = XCTNSPredicateExpectation(
            predicate: NSPredicate(format: "exists == true AND label CONTAINS %@", outcome), object: notice
        )
        XCTAssertEqual(XCTWaiter.wait(for: [activation], timeout: 5), .completed)
    }

    private func reachWithTab(_ element: XCUIElement, in app: XCUIApplication) throws {
        guard element.waitForExistence(timeout: 5) else {
            try reportUnavailable(element, in: app)
            return
        }
        for presses in 0 ... 24 {
            if element.hasFocus {
                let trace = XCTAttachment(string: "\(element.identifier) focused after \(presses) Tab presses")
                trace.name = "Keyboard focus"
                trace.lifetime = .keepAlways
                add(trace)
                return
            }
            if presses < 24 { app.typeKey(XCUIKeyboardKey.tab.rawValue, modifierFlags: []) }
        }
        let visual = XCTAttachment(screenshot: app.screenshot())
        visual.name = "\(element.identifier) after 24 Tab events"
        visual.lifetime = .keepAlways
        add(visual)
        XCTFail("No Full Keyboard Access focus was reported on \(element.identifier) after 24 Tab events")
        throw MissingControl.unavailable
    }
}
