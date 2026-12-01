import XCTest

@MainActor
final class LifecycleUITests: XCTestCase {
    func testReleasedHandleAndActualProcessRelaunchPreserveSyntheticData() throws {
        let app = XCUIApplication()
        app.launch()
        let status = app.staticTexts["state"]
        XCTAssertTrue(app.buttons["write"].waitForExistence(timeout: 10))
        app.buttons["write"].tap()
        XCTAssertTrue(NSPredicate(format: "label == %@", "saved").evaluate(with: status) ||
                      status.waitForExistence(timeout: 5))
        expectation(for: NSPredicate(format: "label == %@", "saved"), evaluatedWith: status)
        waitForExpectations(timeout: 15)
        app.buttons["release"].tap()
        expectation(for: NSPredicate(format: "label == %@", "released"), evaluatedWith: status)
        waitForExpectations(timeout: 5)
        app.buttons["reopen"].tap()
        expectation(for: NSPredicate(format: "label == %@", "busy"), evaluatedWith: status)
        waitForExpectations(timeout: 15)
        app.terminate()
        app.launch()
        XCTAssertTrue(app.buttons["late-failure"].waitForExistence(timeout: 10))
        app.buttons["late-failure"].tap()
        expectation(for: NSPredicate(format: "label == %@", "late-failed"), evaluatedWith: app.staticTexts["state"])
        waitForExpectations(timeout: 15)
        app.buttons["reopen"].tap()
        expectation(for: NSPredicate(format: "label == %@", "busy"), evaluatedWith: app.staticTexts["state"])
        waitForExpectations(timeout: 15)
        app.terminate()
        app.launch()
        XCTAssertTrue(app.buttons["reopen"].waitForExistence(timeout: 10))
        app.buttons["reopen"].tap()
        expectation(for: NSPredicate(format: "label == %@", "reopened-137"), evaluatedWith: app.staticTexts["state"])
        waitForExpectations(timeout: 15)
    }
}
