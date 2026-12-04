import XCTest

final class FastingAppLaunchTests: XCTestCase {
    private let foodLink = "dev.local.fastingapp://open/food-draft"

    @MainActor
    private func launchShell(_ app: XCUIApplication) {
        app.launchArguments = ["-welcomeAcknowledged.v1", "YES"] + app.launchArguments.filter { $0 != "-welcomeAcknowledged.v1" && $0 != "YES" }
        app.launch()
    }

    @MainActor
    func testManualFoodDraftPreviewsAndKeepsAmountsAcrossEntryPoints() {
        let app = XCUIApplication()
        app.launchArguments = ["-AppleLocale", "en_US"]
        app.launchEnvironment["FASTING_UI_TEST_PREFERENCE_STORE"] = "unavailable"
        launchShell(app)

        let todayFood = app.buttons["logging.todayFood"]
        XCTAssertTrue(todayFood.waitForExistence(timeout: 10))
        todayFood.tap()
        let addItem = app.buttons["logging.food.addItem"]
        XCTAssertTrue(addItem.waitForExistence(timeout: 5))
        addItem.tap()
        let name = app.textFields["logging.food.name"]
        XCTAssertTrue(name.waitForExistence(timeout: 5))
        name.tap()
        name.typeText("Synthetic oats")
        let energy = app.textFields["logging.food.energy"]
        revealFoodField(energy, in: app)
        energy.tap()
        energy.typeText("0")

        let preview = app.buttons["logging.food.preview"]
        revealFoodField(preview, in: app)
        preview.tap()
        let total = app.descendants(matching: .any)["logging.food.total.energy"].firstMatch
        let protein = app.descendants(matching: .any)["logging.food.total.protein"].firstMatch
        revealFoodField(protein, in: app)
        XCTAssertEqual(total.value as? String, "0 kcal")
        XCTAssertEqual(protein.value as? String, "Unknown")

        app.buttons["logging.food.keep"].tap()
        XCTAssertTrue(name.waitForNonExistence(timeout: 5))
        app.buttons["logging.add"].firstMatch.tap()
        let option = app.buttons["logging.food"]
        XCTAssertTrue(option.waitForExistence(timeout: 5))
        option.tap()
        XCTAssertTrue(name.waitForExistence(timeout: 5))
        XCTAssertEqual(name.value as? String, "Synthetic oats")
        XCTAssertEqual(energy.value as? String, "0")

        let discard = app.buttons["logging.food.discard"]
        revealFoodField(discard, in: app)
        discard.tap()
        app.alerts["Discard draft?"].buttons["Discard"].tap()
        XCTAssertTrue(name.waitForNonExistence(timeout: 5))
        todayFood.tap()
        XCTAssertTrue(addItem.waitForExistence(timeout: 5))
        XCTAssertFalse(name.exists)
        XCTAssertFalse(preview.exists)
    }

    @MainActor
    private func revealFoodField(_ element: XCUIElement, in app: XCUIApplication, file: StaticString = #filePath, line: UInt = #line) {
        for _ in 0..<5 where !element.isHittable { app.swipeUp() }
        XCTAssertTrue(element.isHittable, file: file, line: line)
    }

    @MainActor
    func testColdFoodLinkPresentsDraftAfterGuestWelcome() throws {
        let app = XCUIApplication()
        app.launchEnvironment["FASTING_UI_TEST_RESET_WELCOME"] = "1"
        app.launch()
        let welcome = app.buttons["welcome.continueAsGuest"]
        XCTAssertTrue(welcome.waitForExistence(timeout: 10))
        app.terminate()
        XCTAssertEqual(app.state, .notRunning)

        XCUIDevice.shared.system.open(try XCTUnwrap(URL(string: foodLink)))
        XCTAssertTrue(welcome.waitForExistence(timeout: 15))
        let note = app.descendants(matching: .any)["logging.food.note"].firstMatch
        XCTAssertFalse(note.exists)
        welcome.tap()
        XCTAssertTrue(note.waitForExistence(timeout: 10))
        app.buttons["logging.food.keep"].tap()
        XCTAssertTrue(app.navigationBars["Today"].waitForExistence(timeout: 5))
    }

    @MainActor
    func testWarmFoodLinkKeepsDraftAndReturnsToSettings() throws {
        let app = XCUIApplication()
        app.launchEnvironment["FASTING_UI_TEST_PREFERENCE_STORE"] = "unavailable"
        launchShell(app)
        let me = app.tabBars.buttons["Me"]
        XCTAssertTrue(me.waitForExistence(timeout: 10))
        me.tap()
        app.buttons["settings.open"].tap()
        let settings = app.navigationBars["Settings"]
        XCTAssertTrue(settings.waitForExistence(timeout: 5))

        let url = try XCTUnwrap(URL(string: foodLink))
        XCUIDevice.shared.system.open(url)
        let note = app.descendants(matching: .any)["logging.food.note"].firstMatch
        XCTAssertTrue(note.waitForExistence(timeout: 10))
        note.tap()
        note.typeText("Sample meal 618")
        app.buttons["logging.food.keep"].tap()
        XCTAssertTrue(note.waitForNonExistence(timeout: 5))
        XCTAssertTrue(settings.waitForExistence(timeout: 5))
        XCTAssertTrue(me.isSelected)

        XCUIDevice.shared.system.open(url)
        XCTAssertTrue(note.waitForExistence(timeout: 10))
        XCTAssertEqual(note.value as? String, "Sample meal 618")
        app.buttons["logging.food.keep"].tap()
        XCTAssertTrue(settings.waitForExistence(timeout: 5))
    }

    @MainActor
    func testFoodLinkUsesOpenChooserAndRejectsQueryInput() throws {
        let app = XCUIApplication()
        app.launchEnvironment["FASTING_UI_TEST_PREFERENCE_STORE"] = "unavailable"
        launchShell(app)
        let add = app.buttons["logging.add"].firstMatch
        XCTAssertTrue(add.waitForExistence(timeout: 10))
        let explore = app.tabBars.buttons["Explore"]
        explore.tap()
        add.tap()
        let option = app.buttons["logging.food"]
        XCTAssertTrue(option.waitForExistence(timeout: 5))

        XCUIDevice.shared.system.open(try XCTUnwrap(URL(string: foodLink + "?note=synthetic")))
        let note = app.descendants(matching: .any)["logging.food.note"].firstMatch
        XCTAssertFalse(note.waitForExistence(timeout: 2))
        XCTAssertTrue(option.isHittable)

        let url = try XCTUnwrap(URL(string: foodLink))
        XCUIDevice.shared.system.open(url)
        XCTAssertTrue(note.waitForExistence(timeout: 10))
        note.tap()
        note.typeText("Synthetic draft")
        app.buttons["logging.food.discard"].tap()
        let discard = app.alerts["Discard draft?"]
        XCTAssertTrue(discard.waitForExistence(timeout: 5))
        XCUIDevice.shared.system.open(url)
        XCUIDevice.shared.system.open(url)
        XCTAssertTrue(discard.waitForExistence(timeout: 5))
        discard.buttons["Cancel"].tap()
        XCTAssertEqual(note.value as? String, "Synthetic draft")
        app.buttons["logging.food.keep"].tap()
        XCTAssertTrue(note.waitForNonExistence(timeout: 5))
        XCTAssertFalse(note.waitForExistence(timeout: 2))
        XCTAssertTrue(explore.isSelected)
    }

    @MainActor
    func testSharedFoodDraftPreservesTabAndStackAcrossBothEntryPoints() {
        let app = XCUIApplication()
        app.launchEnvironment["FASTING_UI_TEST_PREFERENCE_STORE"] = "unavailable"
        launchShell(app)
        let tabs = app.tabBars.firstMatch
        XCTAssertTrue(tabs.waitForExistence(timeout: 10))
        XCTAssertEqual(tabs.buttons.allElementsBoundByIndex.map(\.label), ["Today", "Explore", "Me"])

        tabs.buttons["Me"].tap()
        app.buttons["settings.open"].tap()
        XCTAssertTrue(app.navigationBars["Settings"].waitForExistence(timeout: 5))

        tabs.buttons["Explore"].tap()
        let add = app.buttons["logging.add"].firstMatch
        XCTAssertTrue(add.waitForExistence(timeout: 5))
        add.tap()
        let foodChoice = app.buttons["logging.food"]
        XCTAssertTrue(foodChoice.waitForExistence(timeout: 5))
        foodChoice.tap()

        let note = app.descendants(matching: .any)["logging.food.note"].firstMatch
        XCTAssertTrue(note.waitForExistence(timeout: 5))
        note.tap()
        note.typeText("Sample meal 427")
        XCTAssertEqual(note.value as? String, "Sample meal 427")
        app.buttons["logging.food.keep"].tap()
        XCTAssertTrue(note.waitForNonExistence(timeout: 5))
        XCTAssertTrue(app.navigationBars["Explore"].waitForExistence(timeout: 5))
        XCTAssertTrue(tabs.buttons["Explore"].isSelected)
        XCTAssertTrue(add.isHittable)

        tabs.buttons["Today"].tap()
        let todayFood = app.buttons["logging.todayFood"]
        XCTAssertTrue(todayFood.waitForExistence(timeout: 5))
        todayFood.tap()
        XCTAssertTrue(note.waitForExistence(timeout: 5))
        XCTAssertEqual(note.value as? String, "Sample meal 427")
        app.buttons["logging.food.discard"].tap()
        let discard = app.alerts["Discard draft?"]
        XCTAssertTrue(discard.waitForExistence(timeout: 5))
        discard.buttons["Discard"].tap()
        XCTAssertTrue(note.waitForNonExistence(timeout: 5))
        XCTAssertTrue(tabs.buttons["Today"].isSelected)

        todayFood.tap()
        XCTAssertTrue(note.waitForExistence(timeout: 5))
        XCTAssertFalse(app.buttons["logging.food.discard"].exists)
        app.buttons["logging.food.keep"].tap()
        XCTAssertTrue(note.waitForNonExistence(timeout: 5))

        tabs.buttons["Me"].tap()
        XCTAssertTrue(app.navigationBars["Settings"].waitForExistence(timeout: 5))
    }

    @MainActor
    func testGuestWelcomeContinuesAndSurvivesRelaunch() {
        let app = XCUIApplication()
        app.launchEnvironment["FASTING_UI_TEST_RESET_WELCOME"] = "1"
        app.launch()
        XCTAssertTrue(app.staticTexts["welcome.title"].waitForExistence(timeout: 10))
        XCTAssertTrue(app.staticTexts["Continue without an account. No health information is requested here."].exists)
        XCTAssertTrue(app.staticTexts["Daily tracking, learning, and progress are being built."].exists)
        XCTAssertFalse(app.tabBars.firstMatch.exists)
        let continueButton = app.buttons["welcome.continueAsGuest"]
        XCTAssertTrue(continueButton.isHittable)
        continueButton.tap()
        XCTAssertTrue(app.navigationBars["Today"].waitForExistence(timeout: 10))
        XCTAssertTrue(app.staticTexts["Daily tracking is being built."].exists)
        app.terminate()
        app.launchEnvironment.removeValue(forKey: "FASTING_UI_TEST_RESET_WELCOME")
        app.launch()
        XCTAssertTrue(app.navigationBars["Today"].waitForExistence(timeout: 10))
        XCTAssertFalse(app.buttons["welcome.continueAsGuest"].exists)
    }

    @MainActor
    func testWelcomeAdaptsToLargestText() {
        let app = XCUIApplication()
        app.launchEnvironment["FASTING_UI_TEST_RESET_WELCOME"] = "1"
        app.launchArguments = ["-UIPreferredContentSizeCategoryName", "UICTContentSizeCategoryL"]
        app.launch()
        let title = app.staticTexts["welcome.title"]
        XCTAssertTrue(title.waitForExistence(timeout: 10))
        let standardHeight = title.frame.height
        app.terminate()
        app.launchArguments = ["-UIPreferredContentSizeCategoryName", "UICTContentSizeCategoryAccessibilityXXXL"]
        app.launch()
        XCTAssertTrue(title.waitForExistence(timeout: 10))
        XCTAssertGreaterThan(title.frame.height, standardHeight)
        let button = app.buttons["welcome.continueAsGuest"]
        if !button.isHittable { app.swipeUp() }
        XCTAssertTrue(button.isHittable)
        button.tap()
        XCTAssertTrue(app.navigationBars["Today"].waitForExistence(timeout: 10))
    }

    @MainActor
    func testTabOrderAndMedsPreferenceSurvivesRelaunchAndRemoval() {
        let app = XCUIApplication()
        app.launchEnvironment["FASTING_UI_TEST_PREFERENCE_STORE"] = "synthetic"
        launchShell(app)
        let tabBar = app.tabBars.firstMatch
        let tabsAppeared = tabBar.waitForExistence(timeout: 10)
        XCTAssertTrue(tabsAppeared)

        app.tabBars.buttons["Me"].tap()
        app.buttons["settings.open"].tap()
        let medsSwitch = app.switches["settings.medsMode"]
        let switchAppeared = medsSwitch.waitForExistence(timeout: 5)
        XCTAssertTrue(switchAppeared)
        if medsSwitch.value as? String == "1" {
            medsSwitch.coordinate(withNormalizedOffset: CGVector(dx: 0.9, dy: 0.5)).tap()
        }
        let baseTabs = tabBar.buttons.allElementsBoundByIndex.map(\.label)
        XCTAssertEqual(baseTabs, ["Today", "Explore", "Me"])

        app.tabBars.buttons["Explore"].tap()
        let exploreAppeared = app.navigationBars["Explore"].waitForExistence(timeout: 5)
        XCTAssertTrue(exploreAppeared)
        app.tabBars.buttons["Me"].tap()
        let settingsPreserved = app.navigationBars["Settings"].waitForExistence(timeout: 5)
        XCTAssertTrue(settingsPreserved)

        // XCTest exposes the entire toggle row as the switch's frame. Tap the
        // switch at the trailing edge, not the row's noninteractive midpoint.
        let switchFrame = medsSwitch.frame
        let trace = XCTAttachment(string: "Switch frame: \(switchFrame); tap: (\(switchFrame.minX + switchFrame.width * 0.9), \(switchFrame.midY))\n\(app.debugDescription)")
        trace.name = "Meds switch hierarchy and tap geometry"
        trace.lifetime = .keepAlways
        add(trace)
        let screenshot = XCTAttachment(screenshot: app.screenshot())
        screenshot.name = "Meds switch before enabling"
        screenshot.lifetime = .keepAlways
        add(screenshot)
        medsSwitch.coordinate(withNormalizedOffset: CGVector(dx: 0.9, dy: 0.5)).tap()
        let enabledValue = medsSwitch.value as? String
        XCTAssertEqual(enabledValue, "1", "The Meds preference must turn on")
        guard enabledValue == "1" else {
            let screenshot = XCTAttachment(screenshot: app.screenshot())
            screenshot.name = "Meds switch did not enable"
            screenshot.lifetime = .keepAlways
            add(screenshot)
            return
        }
        let enabledScreenshot = XCTAttachment(screenshot: app.screenshot())
        enabledScreenshot.name = "Meds switch enabled"
        enabledScreenshot.lifetime = .keepAlways
        add(enabledScreenshot)
        let medsAppeared = app.tabBars.buttons["Meds"].waitForExistence(timeout: 5)
        let tabsWithMeds = tabBar.buttons.allElementsBoundByIndex.map(\.label)
        XCTAssertTrue(medsAppeared)
        XCTAssertEqual(tabsWithMeds, ["Today", "Explore", "Me", "Meds"])

        medsSwitch.coordinate(withNormalizedOffset: CGVector(dx: 0.9, dy: 0.5)).tap()
        let medsHiddenWhileInMe = app.tabBars.buttons["Meds"].waitForNonExistence(timeout: 5)
        let meStillSelected = app.tabBars.buttons["Me"].isSelected
        XCTAssertTrue(medsHiddenWhileInMe)
        XCTAssertTrue(meStillSelected)
        medsSwitch.coordinate(withNormalizedOffset: CGVector(dx: 0.9, dy: 0.5)).tap()
        let medsReenabled = app.tabBars.buttons["Meds"].waitForExistence(timeout: 5)
        XCTAssertTrue(medsReenabled)
        app.terminate()
        launchShell(app)

        let medsRestored = app.tabBars.buttons["Meds"].waitForExistence(timeout: 10)
        XCTAssertTrue(medsRestored)
        app.tabBars.buttons["Meds"].tap()
        XCTAssertTrue(app.buttons["logging.add"].firstMatch.waitForExistence(timeout: 5))
        app.buttons["settings.open"].tap()
        let switchRestored = medsSwitch.waitForExistence(timeout: 5)
        let switchValue = medsSwitch.value as? String
        XCTAssertTrue(switchRestored)
        XCTAssertEqual(switchValue, "1")
        medsSwitch.coordinate(withNormalizedOffset: CGVector(dx: 0.9, dy: 0.5)).tap()
        let medsRemoved = app.tabBars.buttons["Meds"].waitForNonExistence(timeout: 5)
        let todayRestored = app.navigationBars["Today"].waitForExistence(timeout: 5)
        XCTAssertTrue(medsRemoved)
        XCTAssertTrue(todayRestored)
        let todaySelected = app.tabBars.buttons["Today"].isSelected
        XCTAssertTrue(todaySelected)

        app.terminate()
        launchShell(app)
        let tabsRestored = app.tabBars.buttons["Today"].waitForExistence(timeout: 10)
        let medsStillPresent = app.tabBars.buttons["Meds"].exists
        XCTAssertTrue(tabsRestored)
        XCTAssertFalse(medsStillPresent)
    }

    @MainActor
    func testUnavailablePreferenceDisablesMedsAndOffersRetry() {
        let app = XCUIApplication()
        app.launchEnvironment["FASTING_UI_TEST_PREFERENCE_STORE"] = "unavailable"
        launchShell(app)
        app.tabBars.buttons["Me"].tap()
        app.buttons["settings.open"].tap()
        let message = app.staticTexts["The Meds setting is unavailable. Try again."]
        let errorAppeared = message.waitForExistence(timeout: 10)
        let modeEnabled = app.switches["settings.medsMode"].isEnabled
        let modeValue = app.switches["settings.medsMode"].value as? String
        XCTAssertTrue(errorAppeared)
        XCTAssertFalse(modeEnabled)
        XCTAssertEqual(modeValue, "Unavailable")
        app.buttons["Retry"].tap()
        let errorRemains = message.waitForExistence(timeout: 5)
        let medsPresent = app.tabBars.buttons["Meds"].exists
        XCTAssertTrue(errorRemains)
        XCTAssertFalse(medsPresent)
    }

    @MainActor
    func testGuestPrivacyReportsAccountAndPurposeAvailability() {
        let app = XCUIApplication()
        app.launchEnvironment["FASTING_UI_TEST_PREFERENCE_STORE"] = "unavailable"
        launchShell(app)
        let me = app.tabBars.buttons["Me"]
        XCTAssertTrue(me.waitForExistence(timeout: 10))
        me.tap()
        app.buttons["settings.open"].tap()
        let privacy = app.buttons["settings.accountPrivacy"]
        XCTAssertTrue(privacy.waitForExistence(timeout: 5))
        privacy.tap()

        let bar = app.navigationBars["Account & privacy"]
        XCTAssertTrue(bar.waitForExistence(timeout: 5))
        let account = app.descendants(matching: .any)["privacy.account"].firstMatch
        XCTAssertTrue(account.exists)
        XCTAssertEqual(account.value as? String, "Guest")

        for id in ["privacy.cloudSync", "privacy.cloudAI", "privacy.cloudPhotos", "privacy.privateSharing"] {
            let service = app.descendants(matching: .any)[id].firstMatch
            XCTAssertTrue(service.exists, "Missing service status \(id)")
            XCTAssertEqual(service.value as? String, "Unavailable")
        }

        bar.buttons.firstMatch.tap()
        XCTAssertTrue(app.navigationBars["Settings"].waitForExistence(timeout: 5))
        XCTAssertTrue(me.isSelected)
    }

    @MainActor
    func testShellAdaptsToLargestText() {
        let app = XCUIApplication()
        app.launchArguments = ["-UIPreferredContentSizeCategoryName", "UICTContentSizeCategoryL"]
        launchShell(app)
        let title = app.staticTexts["Your daily view"]
        let message = app.staticTexts["Daily tracking is being built."]
        let standardAppeared = title.waitForExistence(timeout: 10)
        let standardHeight = title.frame.height
        XCTAssertTrue(standardAppeared)
        let light = XCTAttachment(screenshot: app.screenshot())
        light.name = "Today, standard text"
        light.lifetime = .keepAlways
        add(light)
        app.terminate()

        app.launchArguments = ["-UIPreferredContentSizeCategoryName", "UICTContentSizeCategoryAccessibilityXXXL"]
        launchShell(app)
        let largeAppeared = title.waitForExistence(timeout: 10)
        let largeHeight = title.frame.height
        let messageAppeared = message.exists
        let titleHittable = title.isHittable
        XCTAssertTrue(largeAppeared)
        XCTAssertTrue(messageAppeared)
        XCTAssertTrue(titleHittable)
        XCTAssertGreaterThan(largeHeight, standardHeight, "The title must grow at accessibility text sizes")
        let dark = XCTAttachment(screenshot: app.screenshot())
        dark.name = "Today, largest accessibility text"
        dark.lifetime = .keepAlways
        add(dark)

        let addButton = app.buttons["logging.add"].firstMatch
        XCTAssertTrue(addButton.isHittable)
        addButton.tap()
        XCTAssertTrue(app.buttons["logging.food"].waitForExistence(timeout: 5))
        app.buttons["logging.close"].tap()
        XCTAssertTrue(app.buttons["logging.food"].waitForNonExistence(timeout: 5))
        XCTAssertTrue(addButton.isHittable)
    }
}
