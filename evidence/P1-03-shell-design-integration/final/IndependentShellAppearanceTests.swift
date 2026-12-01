import XCTest

final class IndependentShellAppearanceTests: XCTestCase {
    @MainActor
    func testShellInSystemAppearanceAndTextSize() {
        let app = XCUIApplication()
        app.launchEnvironment["FASTING_UI_TEST_PREFERENCE_STORE"] = "synthetic"
        app.launch()
        let today = app.staticTexts["Your daily view"]
        XCTAssertTrue(today.waitForExistence(timeout: 10))
        let description = app.staticTexts["Daily tracking is being built."]
        XCTAssertTrue(description.exists)
        XCTAssertTrue(description.isHittable)
        let trace = XCTAttachment(string: "Today title=\(today.frame), body=\(description.frame)\n\(app.debugDescription)")
        trace.name = "Today typography geometry"; trace.lifetime = .keepAlways; add(trace)
        capture(app, "Today")

        app.tabBars.buttons["Explore"].tap()
        let explore = app.staticTexts["Learning and challenges are being built."]
        XCTAssertTrue(explore.waitForExistence(timeout: 5)); XCTAssertTrue(explore.isHittable)
        capture(app, "Explore")

        app.tabBars.buttons["Me"].tap()
        let me = app.staticTexts["History and progress are being built."]
        XCTAssertTrue(me.waitForExistence(timeout: 5)); XCTAssertTrue(me.isHittable)
        capture(app, "Me")
        app.buttons["settings.open"].tap()
        let toggle = app.switches["settings.medsMode"]
        XCTAssertTrue(toggle.waitForExistence(timeout: 5))
        let enabled = expectation(for: NSPredicate(format: "isEnabled == true"), evaluatedWith: toggle)
        wait(for: [enabled], timeout: 5)
        if toggle.value as? String == "1" {
            toggle.coordinate(withNormalizedOffset: CGVector(dx: 0.9, dy: 0.5)).tap()
        }
        let offValue = toggle.value as? String
        XCTAssertEqual(offValue, "0")
        capture(app, "Settings off")
        let offTrace = XCTAttachment(string: "off toggle frame=\(toggle.frame) value=\(String(describing: toggle.value))\n\(app.debugDescription)")
        offTrace.name = "Settings off accessibility hierarchy"; offTrace.lifetime = .keepAlways; add(offTrace)
        toggle.coordinate(withNormalizedOffset: CGVector(dx: 0.9, dy: 0.5)).tap()
        let meds = app.tabBars.buttons["Meds"]
        XCTAssertTrue(meds.waitForExistence(timeout: 5))
        let onValue = toggle.value as? String
        XCTAssertEqual(onValue, "1")
        capture(app, "Settings on")
        let onTrace = XCTAttachment(string: "on toggle frame=\(toggle.frame) value=\(String(describing: toggle.value))\n\(app.debugDescription)")
        onTrace.name = "Settings on accessibility hierarchy"; onTrace.lifetime = .keepAlways; add(onTrace)
        meds.tap()
        let message = app.staticTexts["Medication tracking is being built."]
        XCTAssertTrue(message.waitForExistence(timeout: 5)); XCTAssertTrue(message.isHittable)
        capture(app, "Meds")
        app.buttons["settings.open"].tap()
        XCTAssertTrue(toggle.waitForExistence(timeout: 5))
        toggle.coordinate(withNormalizedOffset: CGVector(dx: 0.9, dy: 0.5)).tap()
        XCTAssertTrue(meds.waitForNonExistence(timeout: 5))
        XCTAssertTrue(app.navigationBars["Today"].waitForExistence(timeout: 5))
    }
    @MainActor
    private func capture(_ app: XCUIApplication, _ name: String) {
        let screenshot = XCTAttachment(screenshot: app.screenshot()); screenshot.name = name; screenshot.lifetime = .keepAlways; add(screenshot)
    }
}
