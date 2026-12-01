import XCTest

// Append to the existing test source in a scratch archive so this check can
// reuse its navigation helpers without changing the mutation campaign inputs.
extension NavigationStudyUITests {
    func testSystemTypographyKeepsEndVisibleAndOperable() throws {
        let app = try launchFreshStudy()
        defer { app.terminate() }

        let end = app.buttons["today.endSample"]
        guard end.waitForExistence(timeout: 5) else {
            try reportUnavailable(end, in: app)
            return
        }
        let window = app.windows.firstMatch.frame
        let top = max(window.minY, app.navigationBars["Today"].frame.maxY)
        let bottom = min(window.maxY, app.tabBars.firstMatch.frame.minY)
        let viewport = CGRect(x: window.minX, y: top, width: window.width, height: bottom - top)
        let target = end.frame
        let trace = XCTAttachment(string: "System text End frame: \(target)\nVisible viewport: \(viewport)")
        trace.name = "End geometry with system text setting"
        trace.lifetime = .keepAlways
        add(trace)

        XCTAssertEqual(end.label, "End sample fast")
        XCTAssertTrue(end.isHittable)
        XCTAssertTrue(viewport.contains(target), "End must be visible before any scrolling")
        XCTAssertGreaterThanOrEqual(target.width, 44)
        XCTAssertGreaterThanOrEqual(target.height, 44)
        end.tap()
        XCTAssertTrue(app.staticTexts["study.notice"].label.contains("No fast exists or was changed"))
    }
}
