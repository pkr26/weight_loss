import XCTest

final class FixtureUITests: XCTestCase {
    @MainActor
    func testLightAndDarkAtNormalAndAccessibilitySizes() {
        for dark in [false, true] {
            let app = XCUIApplication()
            app.launchEnvironment["FIXTURE_DARK"] = dark ? "1" : "0"
            app.launchEnvironment["FIXTURE_ACCESSIBILITY"] = "0"
            app.launch()
            let title = app.staticTexts["A calm place to begin"]
            let body = app.staticTexts["A little space for the things that matter today."]
            XCTAssertTrue(title.waitForExistence(timeout: 10))
            let normalHeight = body.frame.height
            let regular = XCTAttachment(screenshot: app.screenshot()); regular.name = "\(dark ? "dark" : "light") normal"; regular.lifetime = .keepAlways; add(regular)
            app.terminate()
            app.launchEnvironment["FIXTURE_ACCESSIBILITY"] = "1"
            app.launch()
            let largeTitle = app.staticTexts["A calm place to begin"]
            XCTAssertTrue(largeTitle.waitForExistence(timeout: 10))
            let largeBody = app.staticTexts["A little space for the things that matter today."]
            let largeHeight = largeBody.frame.height
            XCTAssertGreaterThan(largeHeight, normalHeight, "Body text should grow at accessibility5")
            let trace = XCTAttachment(string: "\(dark ? "dark" : "light"): normal body height=\(normalHeight); accessibility5 body height=\(largeHeight)\n\(app.debugDescription)")
            trace.name = "\(dark ? "dark" : "light") type geometry"; trace.lifetime = .keepAlways; add(trace)
            let large = XCTAttachment(screenshot: app.screenshot()); large.name = "\(dark ? "dark" : "light") accessibility5"; large.lifetime = .keepAlways; add(large)
            let scroll = app.scrollViews.firstMatch
            let supportive = app.staticTexts["Secondary text on the same surface."]
            for _ in 0..<5 where !supportive.isHittable { scroll.swipeUp() }
            XCTAssertTrue(supportive.isHittable, "Scrollable fixture should expose final content at accessibility5")
            app.terminate()
        }
    }
}
