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
        try checkKeyboardAccessSwitch(in: settings, enabled: false, mayChange: false)
        do {
            try checkKeyboardAccessSwitch(in: settings, enabled: true, mayChange: true)
        } catch {
            try restoreSystemKeyboardAccess(settings)
            throw error
        }
        return settings
    }

    private func restoreSystemKeyboardAccess(_ settings: XCUIApplication, after app: XCUIApplication? = nil) throws {
        if let app, app.state != .notRunning {
            app.terminate()
        }
        settings.activate()
        try openSystemKeyboardAccess(settings)
        try checkKeyboardAccessSwitch(in: settings, enabled: false, mayChange: true)
    }

    private func openSystemKeyboardAccess(_ settings: XCUIApplication) throws {
        let navigation = settings.navigationBars
        if navigation["Full Keyboard Access"].exists { return }
        if !navigation["Keyboards & Typing"].exists {
            if !navigation["Accessibility"].exists {
                if !navigation["Settings"].exists {
                    settings.terminate()
                    settings.launch()
                }
                try openAccessibilitySettings(settings)
            }
            try openSettingsRow("Keyboards & Typing", in: settings)
            try waitForSettingsPage("Keyboards & Typing", in: settings)
        }
        try openSettingsRow("Full Keyboard Access", in: settings)
        try waitForSettingsPage("Full Keyboard Access", in: settings)
    }

    private func checkKeyboardAccessSwitch(in settings: XCUIApplication, enabled: Bool, mayChange: Bool) throws {
        let title = "Full Keyboard Access"
        let row = try revealSettingsElement(settings.switches["FKAEnabledSwitch"], in: settings, title: title)
        let desired = enabled ? "1" : "0"
        guard let before = row.value as? String, ["0", "1"].contains(before) else {
            try failSettingsNavigation(title, in: settings)
            return
        }
        if before != desired {
            guard mayChange else {
                XCTFail("The stock Full Keyboard Access switch must already be off")
                throw MissingControl.unavailable
            }
            // The first tap can be consumed when Settings is reactivated.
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

    private func verifyKeyboardEnd(in app: XCUIApplication) throws {
        try reachWithTab(app.buttons["layout.provisionalA"], in: app)
        app.typeKey(XCUIKeyboardKey.space.rawValue, modifierFlags: [])
        XCTAssertTrue(app.staticTexts["Provisional A · order not verified"].waitForExistence(timeout: 5))

        let end = app.buttons["today.endSample"]
        try reachWithTab(end, in: app)
        XCTAssertEqual(end.label, "End sample fast")

        app.typeKey(XCUIKeyboardKey.tab.rawValue, modifierFlags: .shift)
        XCTAssertFalse(end.hasFocus, "Shift-Tab must move focus away from End")
        let previous = app.descendants(matching: .any).allElementsBoundByIndex.first {
            $0.elementType != .application && $0.elementType != .window
                && $0.identifier != end.identifier && !$0.label.isEmpty && $0.hasFocus
        }
        let reverseLabel = try XCTUnwrap(previous?.label, "Shift-Tab must focus another labelled control")
        recordKeyboardState(in: app, as: "Shift-Tab focus on \(reverseLabel)")
        app.typeKey(XCUIKeyboardKey.tab.rawValue, modifierFlags: [])
        XCTAssertTrue(end.hasFocus, "Tab must return focus to End")
        recordKeyboardState(in: app, as: "Tab returns focus to End")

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
                recordKeyboardState(in: app, as: "\(element.identifier) focused after \(presses) Tab presses")
                return
            }
            if presses < 24 { app.typeKey(XCUIKeyboardKey.tab.rawValue, modifierFlags: []) }
        }
        recordKeyboardState(in: app, as: "\(element.identifier) after 24 Tab events")
        XCTFail("No Full Keyboard Access focus was reported on \(element.identifier) after 24 Tab events")
        throw MissingControl.unavailable
    }

    private func recordKeyboardState(in app: XCUIApplication, as name: String) {
        let visual = XCTAttachment(screenshot: app.screenshot())
        visual.name = name
        visual.lifetime = .keepAlways
        add(visual)
    }
}
