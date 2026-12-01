import XCTest

extension NavigationStudyUITests {
    func testSystemAccessibilitySettingsKeepEndAvailable() throws {
        let settings = XCUIApplication(bundleIdentifier: "com.apple.Preferences")
        settings.launch()

        let cases = [
            (label: "stock", bold: false, differentiate: false, motion: false),
            (label: "bold", bold: true, differentiate: false, motion: false),
            (label: "differentiate", bold: false, differentiate: true, motion: false),
            (label: "motion", bold: false, differentiate: false, motion: true),
            (label: "combined", bold: true, differentiate: true, motion: true),
            (label: "restored", bold: false, differentiate: false, motion: false)
        ]
        for item in cases {
            try XCTContext.runActivity(named: item.label) { _ in
                let mayChange = item.label != "stock"
                settings.activate()
                try openAccessibilitySettings(settings)
                try openSettingsRow("Display & Text Size", in: settings)
                try checkAccessibilitySwitch("Bold Text", expected: item.bold, mayChange: mayChange, in: settings)
                try checkAccessibilitySwitch("Differentiate Without Color", expected: item.differentiate,
                                             mayChange: mayChange, in: settings)
                try goBackInSettings(to: "Accessibility", in: settings)
                try openSettingsRow("Motion", in: settings)
                try checkAccessibilitySwitch("Reduce Motion", expected: item.motion, mayChange: mayChange, in: settings)
                try goBackInSettings(to: "Accessibility", in: settings)
                try goBackInSettings(to: "Settings", in: settings)
                try verifyEndWithSystemSettings(caseID: item.label)
            }
        }
    }

    private func openAccessibilitySettings(_ settings: XCUIApplication) throws {
        let title = "Accessibility"
        let row = settings.buttons.matching(identifier: title).firstMatch
        let list = settings.collectionViews["com.apple.settings.sidebar.collectionView"]
        guard list.waitForExistence(timeout: 5) else {
            try failSettingsNavigation(title, in: settings)
            return
        }
        // The Settings root has overlays at both ends of the scrolling list.
        let frame = list.frame
        let upper = frame.minY + frame.height * 0.2
        let lower = frame.minY + frame.height * 0.78
        for _ in 0 ..< 8 {
            if row.exists {
                let position = row.frame.midY
                if row.isHittable, position > upper, position < lower {
                    row.tap()
                    try waitForSettingsPage(title, in: settings)
                    return
                }
                if position < upper {
                    list.swipeDown()
                    continue
                }
            }
            list.swipeUp()
        }
        try failSettingsNavigation(title, in: settings)
    }

    private func openSettingsRow(_ title: String, in settings: XCUIApplication) throws {
        let row = settings.staticTexts.matching(identifier: title).firstMatch
        try revealSettingsElement(row, in: settings, title: title).tap()
    }

    private func goBackInSettings(to title: String, in settings: XCUIApplication) throws {
        let back = settings.navigationBars.firstMatch.buttons.firstMatch
        guard back.waitForExistence(timeout: 5), back.isHittable else {
            try failSettingsNavigation("Back", in: settings)
            return
        }
        back.tap()
        try waitForSettingsPage(title, in: settings)
    }

    private func waitForSettingsPage(_ title: String, in settings: XCUIApplication) throws {
        guard settings.navigationBars[title].waitForExistence(timeout: 5) else {
            try failSettingsNavigation(title, in: settings)
            return
        }
    }

    private func checkAccessibilitySwitch(_ title: String, expected enabled: Bool,
                                          mayChange: Bool, in settings: XCUIApplication) throws {
        let row = settings.switches.matching(identifier: title).firstMatch
        let switchRow = try revealSettingsElement(row, in: settings, title: title)
        let nestedSwitch = switchRow.switches.firstMatch
        let control = nestedSwitch.exists ? nestedSwitch : switchRow
        let desired = enabled ? "1" : "0"
        guard let current = control.value as? String, ["0", "1"].contains(current) else {
            try failSettingsNavigation(title, in: settings)
            return
        }
        if current != desired {
            guard mayChange else {
                XCTFail("Expected the stock \(title) switch to already be off")
                throw MissingControl.unavailable
            }
            control.tap()
        }
        let changed = XCTNSPredicateExpectation(predicate: NSPredicate(format: "value == %@", desired), object: control)
        guard XCTWaiter.wait(for: [changed], timeout: 5) == .completed else {
            try failSettingsNavigation(title, in: settings)
            return
        }
        let evidence = XCTAttachment(string: "\(title): \(current) → \(desired)")
        evidence.name = "Observed Settings switch"
        evidence.lifetime = .keepAlways
        add(evidence)
    }

    private func revealSettingsElement(_ element: XCUIElement, in settings: XCUIApplication,
                                       title: String) throws -> XCUIElement {
        for _ in 0 ..< 7 {
            if element.exists && element.isHittable { return element }
            settings.swipeUp()
        }
        try failSettingsNavigation(title, in: settings)
        return element
    }

    private func failSettingsNavigation(_ title: String, in settings: XCUIApplication) throws {
        let hierarchy = XCTAttachment(string: settings.debugDescription)
        hierarchy.name = "Settings accessibility hierarchy"
        hierarchy.lifetime = .keepAlways
        add(hierarchy)
        XCTFail("The system Settings control \(title) could not be verified")
        throw MissingControl.unavailable
    }

    private func verifyEndWithSystemSettings(caseID: String) throws {
        let app = XCUIApplication()
        app.terminate()
        app.launchEnvironment["P0_ACCESSIBILITY_SETTINGS_CASE"] = caseID
        app.launch()
        defer { app.terminate() }
        try tap(app.buttons["layout.provisionalA"], in: app)

        let end = app.buttons["today.endSample"]
        guard end.waitForExistence(timeout: 5) else {
            try reportUnavailable(end, in: app)
            return
        }
        let window = app.windows.firstMatch.frame
        let top = max(window.minY, app.navigationBars["Today"].frame.maxY)
        let bottom = min(window.maxY, app.tabBars.firstMatch.frame.minY)
        let viewport = CGRect(x: window.minX, y: top, width: window.width, height: bottom - top)
        let geometry = XCTAttachment(string: "End target: \(end.frame)\nViewport: \(viewport)")
        geometry.name = "End geometry with system settings"
        geometry.lifetime = .keepAlways
        add(geometry)
        XCTAssertEqual(end.label, "End sample fast")
        XCTAssertTrue(end.isHittable && viewport.contains(end.frame))
        XCTAssertGreaterThanOrEqual(end.frame.width, 44)
        XCTAssertGreaterThanOrEqual(end.frame.height, 44)
        end.tap()
        try expectLabel(node(app, "study.notice"), contains: "No fast exists or was changed", in: app)
    }
}
