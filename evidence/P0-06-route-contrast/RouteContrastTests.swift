import XCTest

extension NavigationStudyUITests {
    func testCaptureStudyRouteContrast() throws {
        try captureStudyRouteContrast(configuration: "stock")
    }

    func testCaptureCombinedStudyRouteContrast() throws {
        let settings = XCUIApplication(bundleIdentifier: "com.apple.Preferences")
        settings.launch()
        try verifyContrastDisplaySettings(in: settings, enabled: false, mayChange: false)
        do {
            try verifyContrastDisplaySettings(in: settings, enabled: true, mayChange: true)
            try captureStudyRouteContrast(configuration: "combined")
        } catch {
            settings.activate()
            try verifyContrastDisplaySettings(in: settings, enabled: false, mayChange: true)
            throw error
        }
        settings.activate()
        try verifyContrastDisplaySettings(in: settings, enabled: false, mayChange: true)
    }

    private func verifyContrastDisplaySettings(in settings: XCUIApplication, enabled: Bool,
                                               mayChange: Bool) throws {
        let navigation = settings.navigationBars
        if !navigation["Display & Text Size"].exists {
            if !navigation["Accessibility"].exists {
                if !navigation["Settings"].exists {
                    settings.terminate()
                    settings.launch()
                }
                try openAccessibilitySettings(settings)
            }
            try openSettingsRow("Display & Text Size", in: settings)
            try waitForSettingsPage("Display & Text Size", in: settings)
        }
        for title in ["Bold Text", "Differentiate Without Color"] {
            let control = settings.switches.matching(identifier: title).firstMatch
            let row = try revealSettingsElement(control, in: settings, title: title)
            let desired = enabled ? "1" : "0"
            guard let before = row.value as? String, ["0", "1"].contains(before) else {
                try failSettingsNavigation(title, in: settings)
                return
            }
            if before != desired {
                guard mayChange else {
                    XCTFail("Stock \(title) must already be disabled")
                    throw MissingControl.unavailable
                }
                for _ in 0 ..< 3 {
                    if row.value as? String == desired { break }
                    let switchControl = row.switches.firstMatch
                    (switchControl.exists ? switchControl : row).tap()
                    let changed = XCTNSPredicateExpectation(
                        predicate: NSPredicate(format: "value == %@", desired), object: row)
                    if XCTWaiter.wait(for: [changed], timeout: 2) == .completed { break }
                }
            }
            guard row.value as? String == desired else {
                try failSettingsNavigation(title, in: settings)
                return
            }
            let observation = XCTAttachment(string: "\(title): \(before) → \(desired)")
            observation.name = "Observed Settings switch"
            observation.lifetime = .keepAlways
            add(observation)
        }
    }

    private func captureStudyRouteContrast(configuration: String) throws {
        let app = XCUIApplication()
        app.launchEnvironment["P0_ACCESSIBILITY_SETTINGS_CASE"] = configuration
        app.launch()
        defer { app.terminate() }
        try tap(app.buttons["layout.provisionalA"], in: app)
        let end = app.buttons["today.endSample"]
        let food = app.buttons["today.food"]
        let noFast = contrastLabel("No fast is running.", in: app)
        let add = app.buttons["global.add"]
        let tabs = app.tabBars.firstMatch.buttons
        let todayTab = tabs["Today"]
        let exploreTab = tabs["Explore"]
        let meTab = tabs["Me"]
        XCTAssertEqual(add.label, "Add")
        XCTAssertTrue(todayTab.isSelected)
        XCTAssertFalse(exploreTab.isSelected || meTab.isSelected)
        try captureContrastScreen("today", targets: [
            ("endLabel", end), ("foodAction", food), ("todayExplanation", noFast), ("addIcon", add),
            ("tabTodaySelected", todayTab), ("tabExploreUnselected", exploreTab), ("tabMeUnselected", meTab),
        ], in: app)
        end.tap()
        let endOutcome = node(app, "study.notice")
        try expectLabel(endOutcome, contains: "No fast exists or was changed", in: app)
        try captureContrastScreen("end-outcome", targets: [("endOutcome", endOutcome)], in: app)

        try tap(food, in: app, requireScrollInterior: true)
        let keep = app.buttons["editor.keep"]
        let save = app.buttons["editor.saveSession"]
        let discard = app.buttons["Discard unsaved changes"]
        let draftLabel = node(app, "editor.textLabel")
        let foodCopy = contrastLabel("Write sample text only.", in: app)
        try captureContrastScreen("food", targets: [
            ("keepAction", keep), ("saveAction", save), ("discardAction", discard),
            ("draftLabel", draftLabel), ("draftExplanation", foodCopy),
        ], in: app)
        try tap(keep, in: app)
        XCTAssertTrue(node(app, "sheet.notice").waitForNonExistence(timeout: 5))

        try tap(app.tabBars.buttons["Me"], in: app)
        try tap(app.buttons["History route"], in: app, requireScrollInterior: true)
        XCTAssertTrue(app.navigationBars["History"].waitForExistence(timeout: 5))
        XCTAssertTrue(meTab.isSelected)
        XCTAssertFalse(todayTab.isSelected)
        let historyText = contrastLabel("Navigation destination only.", in: app)
        let returnEnd = app.buttons["Return to Today / End task"]
        try captureContrastScreen("history", targets: [
            ("historyExplanation", historyText), ("returnEndAction", returnEnd),
            ("tabMeSelected", meTab), ("tabTodayUnselected", todayTab),
        ], in: app)
        try tap(returnEnd, in: app)
        XCTAssertTrue(app.tabBars.buttons["Today"].isSelected)

        try openSection(app, id: "study.dataStatus", title: "Understand sample data status", anchor: "study.status.choice")
        let choice = node(app, "study.status.choice")
        let explanation = node(app, "study.status.explanation")
        try expectLabel(explanation, contains: "Missing is not measured zero or proof of denied permission", in: app)
        try captureContrastScreen("missing", targets: [("missingExplanation", explanation)], in: app)
        try selectMenu(app, control: choice, option: "Explicit known zero")
        try expectLabel(explanation, contains: "explicitly recorded synthetic count of 0", in: app)
        try captureContrastScreen("known-zero", targets: [("knownZeroExplanation", explanation)], in: app)
    }

    private func contrastLabel(_ prefix: String, in app: XCUIApplication) -> XCUIElement {
        app.staticTexts.matching(NSPredicate(format: "label BEGINSWITH %@", prefix)).firstMatch
    }

    private func captureContrastScreen(_ name: String, targets: [(String, XCUIElement)], in app: XCUIApplication) throws {
        let window = app.windows.firstMatch.frame
        var measurements: [[String: Any]] = []
        for (key, element) in targets {
            guard element.waitForExistence(timeout: 5), element.isHittable else {
                try reportUnavailable(element, in: app)
                return
            }
            var frame = element.frame
            if key.hasPrefix("tab") {
                let symbol = element.images.firstMatch
                guard symbol.exists, symbol.frame.maxY < frame.maxY - 2 else {
                    try reportUnavailable(symbol, in: app)
                    return
                }
                let center = frame.midX
                let bottom = frame.maxY - 2
                frame = CGRect(x: center - frame.width * 0.40, y: symbol.frame.maxY,
                               width: frame.width * 0.80, height: bottom - symbol.frame.maxY)
            }
            XCTAssertTrue(window.contains(frame), "\(key) must be visible in the screenshot")
            measurements.append([
                "key": key, "label": element.label,
                "x": frame.minX - window.minX, "y": frame.minY - window.minY,
                "width": frame.width, "height": frame.height,
            ])
        }
        let data = try JSONSerialization.data(withJSONObject: ["windowWidth": window.width, "windowHeight": window.height, "targets": measurements])
        let metadata = XCTAttachment(data: data, uniformTypeIdentifier: "public.json")
        metadata.name = "contrast-geometry-" + name
        metadata.lifetime = .keepAlways
        add(metadata)
        let screenshot = XCTAttachment(screenshot: app.screenshot())
        screenshot.name = "contrast-screen-" + name
        screenshot.lifetime = .keepAlways
        add(screenshot)
    }
}
