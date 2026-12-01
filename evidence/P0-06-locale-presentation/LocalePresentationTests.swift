import XCTest

extension NavigationStudyUITests {
    private enum LocaleCase: String, CaseIterable {
        case stock, metric, expanded, rtl

        var arguments: [String] {
            switch self {
            case .stock: ["-AppleLanguages", "(en)", "-AppleLocale", "en_US"]
            case .metric: ["-AppleLanguages", "(en)", "-AppleLocale", "fr_FR"]
            case .expanded: ["-AppleLanguages", "(en)", "-AppleLocale", "en_US", "-NSDoubleLocalizedStrings", "YES"]
            case .rtl: ["-AppleTextDirection", "YES", "-NSForceRightToLeftWritingDirection", "YES"]
            }
        }

        var zone: String {
            self == .metric ? "America/New_York" : "America/Phoenix"
        }
    }

    func testLocalePresentationPreservesStudyRoutes() throws {
        let app = XCUIApplication()
        for item in LocaleCase.allCases {
            try XCTContext.runActivity(named: item.rawValue) { _ in
                app.launchArguments = item.arguments
                app.launchEnvironment["P0_LOCALE_CONFIGURATION"] = item.rawValue
                app.launchEnvironment["TZ"] = item.zone
                app.launch()
                defer { app.terminate() }
                try tap(app.buttons["layout.provisionalA"], in: app)
                try verifyLocaleEnd(in: app, item: item)
                try verifyLocaleDraftAndHistory(in: app, item: item)
                if item == .stock || item == .metric {
                    try verifyLocaleStudyDays(in: app, item: item)
                }
            }
        }
    }

    private func verifyLocaleEnd(in app: XCUIApplication, item: LocaleCase) throws {
        let end = app.buttons["today.endSample"]
        guard end.waitForExistence(timeout: 5), end.isHittable else {
            try reportUnavailable(end, in: app)
            return
        }
        XCTAssertEqual(end.label, item == .expanded ? "End sample fast End sample fast" : "End sample fast")
        let window = app.windows.firstMatch.frame
        let nav = app.navigationBars.firstMatch.frame
        let tabs = app.tabBars.firstMatch
        let viewport = CGRect(x: window.minX, y: nav.maxY, width: window.width, height: tabs.frame.minY - nav.maxY)
        let frame = end.frame
        XCTAssertTrue(viewport.contains(frame), "The full End target must fit between the navigation and tab bars")
        XCTAssertGreaterThanOrEqual(frame.width, 44)
        XCTAssertGreaterThanOrEqual(frame.height, 44)

        let tabFrames = try ["Today", "Explore", "Me"].map { name in
            let tab = tabs.buttons[name]
            guard tab.waitForExistence(timeout: 5), tab.isHittable else {
                try reportUnavailable(tab, in: app)
                return CGRect.zero
            }
            return tab.frame
        }
        for (leading, trailing) in zip(tabFrames, tabFrames.dropFirst()) {
            if item == .rtl {
                XCTAssertGreaterThan(leading.midX, trailing.midX, "RTL must mirror the visible tab ordering")
            } else {
                XCTAssertLessThan(leading.midX, trailing.midX, "The provisional tabs must retain visual order")
            }
        }
        let evidence = XCTAttachment(string: "\(end.label) \(frame)\nViewport \(viewport)\nTabs Today / Explore / Me \(tabFrames)")
        evidence.name = item.rawValue + " End and tab geometry"
        evidence.lifetime = .keepAlways
        add(evidence)
        retainLocaleScreen(app, name: item.rawValue + " Today End")
        end.tap()
        try expectLabel(node(app, "study.notice"), contains: "No fast exists or was changed", in: app)
    }

    private func verifyLocaleDraftAndHistory(in app: XCUIApplication, item: LocaleCase) throws {
        let payload = "synthetic draft 1,5"
        let field = node(app, "editor.text")
        let sheet = node(app, "sheet.notice")
        let food = app.buttons["today.food"]
        try tap(food, in: app, requireScrollInterior: true)
        try tap(field, in: app)
        field.typeText(payload)
        try tap(app.buttons["editor.keep"], in: app)
        try waitForLocaleEditorDismissal(sheet, in: app)
        try tap(food, in: app, requireScrollInterior: true)
        XCTAssertEqual(field.value as? String, payload, "The synthetic free-text draft must round-trip exactly")
        try tap(app.buttons["editor.saveSession"], in: app)
        try waitForLocaleEditorDismissal(sheet, in: app)

        let saved = app.staticTexts.matching(NSPredicate(format: "label BEGINSWITH %@", "Food study draft saved for this session only.")).firstMatch
        XCTAssertTrue(saved.waitForExistence(timeout: 5))
        let me = app.tabBars.buttons["Me"]
        let ready = XCTNSPredicateExpectation(predicate: NSPredicate { object, _ in
            (object as? XCUIElement)?.isHittable == true
        }, object: me)
        guard XCTWaiter.wait(for: [ready], timeout: 5) == .completed else {
            try reportUnavailable(me, in: app)
            return
        }
        me.tap()
        let history = app.buttons.matching(NSPredicate(format: "label BEGINSWITH %@", "History route")).firstMatch
        try tap(history, in: app, requireScrollInterior: true)
        XCTAssertTrue(app.navigationBars["History"].waitForExistence(timeout: 5))
        let unavailable = app.staticTexts.matching(NSPredicate(format: "label CONTAINS %@", "charts and personalized guidance are unavailable")).firstMatch
        try reveal(unavailable, in: app)
        XCTAssertTrue(unavailable.isHittable)
        retainLocaleScreen(app, name: item.rawValue + " History availability")

        let returnEnd = app.buttons.matching(NSPredicate(format: "label BEGINSWITH %@", "Return to Today / End task")).firstMatch
        try tap(returnEnd, in: app)
        XCTAssertTrue(app.tabBars.buttons["Today"].isSelected)
        try expectLabel(node(app, "study.notice"), contains: "No fast exists or was changed", in: app)
    }

    private func waitForLocaleEditorDismissal(_ notice: XCUIElement, in app: XCUIApplication) throws {
        guard notice.waitForNonExistence(timeout: 5) else {
            let tree = XCTAttachment(string: app.debugDescription)
            tree.name = "Synthetic editor remained after dismissal"
            tree.lifetime = .keepAlways
            add(tree)
            XCTFail("Wait for the synthetic editor to close before moving to another route")
            throw MissingControl.unavailable
        }
    }

    private func verifyLocaleStudyDays(in app: XCUIApplication, item: LocaleCase) throws {
        try openSection(app, id: "study.disruption", title: "A disrupted sample week", anchor: "study.adaptation.propose")
        try tap(app.buttons["Travel example"], in: app, requireScrollInterior: true)
        let expected = "Declared study window: Nov 14, 2026 · sample day to Nov 18, 2026 · sample day, America/Phoenix. Source: your explicit sample selection."
        let window = app.staticTexts.matching(NSPredicate(format: "label == %@", expected)).firstMatch
        try reveal(window, in: app)
        XCTAssertTrue(window.isHittable)
        retainLocaleScreen(app, name: item.rawValue + " fixed sample days and Phoenix zone")
    }

    private func retainLocaleScreen(_ app: XCUIApplication, name: String) {
        let screenshot = XCTAttachment(screenshot: app.screenshot())
        screenshot.name = name
        screenshot.lifetime = .keepAlways
        add(screenshot)
    }
}
