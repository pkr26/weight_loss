import XCTest
@MainActor final class IndependentUITests: XCTestCase {
    override func setUpWithError() throws { continueAfterFailure = false }
    private func app(_ args: [String] = []) -> XCUIApplication { let app = XCUIApplication(); app.launchArguments = args; app.launch(); return app }
    private func select(_ a: XCUIApplication, id: String = "correction.start.offset", offset: String = "UTC minus, 5 hours, 0 minutes, 0 seconds") {
        let picker = a.buttons[id]
        XCTAssertTrue(picker.waitForExistence(timeout: 10), a.debugDescription)
        if !picker.isHittable { a.swipeUp() }
        picker.tap()
        let option = a.buttons[offset].firstMatch
        XCTAssertTrue(option.waitForExistence(timeout: 3), a.debugDescription)
        option.tap()
    }
    func testActiveProposalCancelAndPrecision() {
        let a = app()
        let confirm = a.buttons["correction.confirm"]
        XCTAssertTrue(confirm.waitForExistence(timeout: 10))
        XCTAssertFalse(confirm.isEnabled)
        let precision = a.staticTexts["correction.start.precision"].label
        print("PRECISION_LABEL: \(precision)")
        XCTAssertTrue(precision.contains("56") && precision.contains("789"), precision)
        select(a)
        XCTAssertTrue(confirm.isEnabled)
        confirm.tap()
        XCTAssertTrue(a.staticTexts["probe.counts"].waitForExistence(timeout: 2))
        let done = NSPredicate(format: "label CONTAINS 'confirm=1'")
        expectation(for: done, evaluatedWith: a.staticTexts["probe.counts"])
        waitForExpectations(timeout: 8)
    }
    func testCancellationAndClockWarningEnd() {
        let a = app(["--dark", "--large"])
        a.buttons["probe.warning"].tap()
        let warning = a.staticTexts["correction.warning"]
        XCTAssertTrue(warning.waitForExistence(timeout: 3))
        let end = a.buttons["correction.end"]
        if !end.isHittable { a.swipeUp() }
        XCTAssertTrue(end.waitForExistence(timeout: 3))
        XCTAssertTrue(end.isHittable)
        XCTAssertEqual(warning.label, "Clock needs review. Edits paused.")
        XCTAssertGreaterThanOrEqual(warning.frame.minY, a.frame.minY)
        XCTAssertLessThanOrEqual(warning.frame.maxY, end.frame.minY)
        let shot = XCTAttachment(screenshot: XCUIScreen.main.screenshot()); shot.name = "active-dark-large"; shot.lifetime = .keepAlways; add(shot)
        end.tap()
        XCTAssertTrue(a.staticTexts["probe.counts"].label.contains("end=1"))
    }
    func testFoldAndExactHistoricalOffset() {
        let a = app(["--scenario=fold"])
        let picker = a.buttons["correction.start.offset"]
        XCTAssertTrue(picker.waitForExistence(timeout: 8))
        picker.tap()
        XCTAssertTrue(a.buttons["UTC minus, 4 hours, 0 minutes, 0 seconds"].exists)
        XCTAssertTrue(a.buttons["UTC minus, 5 hours, 0 minutes, 0 seconds"].exists)
        a.buttons["UTC minus, 5 hours, 0 minutes, 0 seconds"].tap()
        XCTAssertTrue(a.buttons["correction.confirm"].isEnabled)
        a.terminate()
        let b = app(["--scenario=historical"])
        select(b, offset: "UTC minus, 0 hours, 43 minutes, 8 seconds")
        XCTAssertTrue(b.staticTexts["correction.start.precision"].label.contains("987"))
        XCTAssertTrue(b.buttons["correction.confirm"].isEnabled)
    }
    func testCompletedEditWithAnotherActiveFastExposesPinnedEnd() {
        let a = app(["--scenario=completed-active", "--dark", "--large"])
        a.buttons["probe.warning"].tap()
        let warning = a.staticTexts["correction.warning"]
        XCTAssertTrue(warning.waitForExistence(timeout: 5))
        XCTAssertTrue(warning.isHittable, "Clock warning should be visible without scrolling")
        let end = a.buttons["correction.end"]
        XCTAssertTrue(end.waitForExistence(timeout: 5))
        XCTAssertTrue(end.isHittable, "End should be pinned without scrolling")
        XCTAssertEqual(warning.label, "Clock needs review. Edits paused.")
        XCTAssertGreaterThanOrEqual(warning.frame.minY, a.frame.minY)
        XCTAssertLessThanOrEqual(warning.frame.maxY, end.frame.minY)
        XCTAssertGreaterThanOrEqual(end.frame.height, 44)
        let shot = XCTAttachment(screenshot: XCUIScreen.main.screenshot()); shot.name = "completed-active-dark-large"; shot.lifetime = .keepAlways; add(shot)
        end.tap()
        XCTAssertTrue(a.staticTexts["probe.counts"].label.contains("end=1"))
    }
    func testCancelDoesNotPropose() {
        let a = app()
        let cancel = a.buttons["correction.cancel"]
        XCTAssertTrue(cancel.waitForExistence(timeout: 5))
        if !cancel.isHittable { a.swipeUp() }
        cancel.tap()
        XCTAssertTrue(a.staticTexts["probe.counts"].label.contains("cancel=1"))
        XCTAssertTrue(a.staticTexts["probe.counts"].label.contains("confirm=0"))
    }
    func testWarningAndDismissalInvalidateDelayedConfirmation() {
        for action in ["probe.warning", "probe.dismiss"] {
            let a = app(["--hold-confirm"])
            select(a)
            let confirm = a.buttons["correction.confirm"]
            if !confirm.isHittable { a.swipeUp() }
            confirm.tap()
            expectation(for: NSPredicate(format: "label CONTAINS 'entered=true'"), evaluatedWith: a.staticTexts["probe.counts"])
            waitForExpectations(timeout: 5)
            a.buttons[action].tap()
            a.buttons["probe.release"].tap()
            sleep(2)
            XCTAssertTrue(a.staticTexts["probe.counts"].label.contains("confirm=0"), action)
            if action == "probe.warning" {
                XCTAssertTrue(a.buttons["correction.end"].isHittable)
                a.buttons["correction.end"].tap()
                XCTAssertTrue(a.staticTexts["probe.counts"].label.contains("end=1"))
            }
            a.terminate()
        }
    }
    func testNonexistentGapAndHalfHourFold() {
        let a = app(["--scenario=gap"])
        let hour = a.buttons["correction.start.hour"]
        XCTAssertTrue(hour.waitForExistence(timeout: 5))
        hour.tap()
        let two = a.buttons["02"].firstMatch
        XCTAssertTrue(two.waitForExistence(timeout: 3), a.debugDescription)
        two.tap()
        XCTAssertTrue(a.staticTexts["correction.start.unavailable"].waitForExistence(timeout: 10), a.debugDescription)
        XCTAssertFalse(a.buttons["correction.confirm"].isEnabled)
        a.terminate()
        let b = app(["--scenario=lord"])
        let picker = b.buttons["correction.start.offset"]
        XCTAssertTrue(picker.waitForExistence(timeout: 8))
        picker.tap()
        XCTAssertTrue(b.buttons["UTC plus, 11 hours, 0 minutes, 0 seconds"].exists)
        XCTAssertTrue(b.buttons["UTC plus, 10 hours, 30 minutes, 0 seconds"].exists)
    }
    func testOldResolutionCannotReplaceNewZone() {
        let a = app(["--hold-resolve", "--change-zone"])
        expectation(for: NSPredicate(format: "label CONTAINS 'resolving=true'"), evaluatedWith: a.staticTexts["probe.counts"])
        waitForExpectations(timeout: 8)
        a.buttons["probe.change"].tap()
        let zone = a.staticTexts["correction.zone"]
        expectation(for: NSPredicate(format: "label == 'UTC'"), evaluatedWith: zone)
        waitForExpectations(timeout: 5)
        let picker = a.buttons["correction.start.offset"]
        XCTAssertTrue(picker.waitForExistence(timeout: 8))
        a.buttons["probe.release"].tap()
        sleep(1)
        picker.tap()
        XCTAssertTrue(a.buttons["UTC plus, 0 hours, 0 minutes, 0 seconds"].waitForExistence(timeout: 3), a.debugDescription)
        XCTAssertFalse(a.buttons["UTC minus, 5 hours, 0 minutes, 0 seconds"].exists)
    }
    func testFutureProposalIsRejected() {
        let a = app(["--scenario=future"])
        select(a)
        let confirm = a.buttons["correction.confirm"]
        if !confirm.isHittable { a.swipeUp() }
        confirm.tap()
        let error = a.staticTexts["correction.error"]
        XCTAssertTrue(error.waitForExistence(timeout: 8), a.debugDescription)
        XCTAssertTrue(a.staticTexts["probe.counts"].label.contains("confirm=0"))
    }
    func testOverlapRejectsAndRetainsDraft() {
        let a = app(["--scenario=overlap"])
        let hour = a.buttons["correction.start.hour"]
        XCTAssertTrue(hour.waitForExistence(timeout: 5))
        hour.tap()
        let eleven = a.buttons["11"].firstMatch
        XCTAssertTrue(eleven.waitForExistence(timeout: 3), a.debugDescription)
        eleven.tap()
        select(a)
        let confirm = a.buttons["correction.confirm"]
        if !confirm.isHittable { a.swipeUp() }
        confirm.tap()
        XCTAssertTrue(a.staticTexts["correction.error"].waitForExistence(timeout: 8))
        XCTAssertTrue(a.staticTexts["probe.counts"].label.contains("confirm=0"))
        XCTAssertTrue(a.buttons["correction.start.hour"].label.contains("11"))
    }
    func testCompletedValidProposalAndStickyWarning() {
        let a = app(["--scenario=completed"])
        select(a)
        select(a, id: "correction.finish.offset")
        let confirm = a.buttons["correction.confirm"]
        if !confirm.isHittable { a.swipeUp() }
        XCTAssertTrue(confirm.isEnabled)
        confirm.tap()
        expectation(for: NSPredicate(format: "label CONTAINS 'confirm=1'"), evaluatedWith: a.staticTexts["probe.counts"])
        waitForExpectations(timeout: 8)
        a.terminate()
        let b = app()
        b.buttons["probe.warning"].tap()
        b.buttons["probe.warning"].tap()
        XCTAssertTrue(b.staticTexts["correction.warning"].exists)
        XCTAssertFalse(b.buttons["correction.confirm"].isEnabled)
        XCTAssertTrue(b.buttons["correction.end"].isHittable)
    }
    func testDelayedConfirmationRejectsChangedParentInputs() {
        for arg in ["--change-zone", "--change-expected", "--change-history", "--change-observed", "--change-revision"] {
            let a = app(["--hold-confirm", arg])
            select(a)
            let confirm = a.buttons["correction.confirm"]
            if !confirm.isHittable { a.swipeUp() }
            XCTAssertTrue(confirm.isEnabled)
            confirm.tap()
            let entered = NSPredicate(format: "label CONTAINS 'entered=true'")
            expectation(for: entered, evaluatedWith: a.staticTexts["probe.counts"])
            waitForExpectations(timeout: 5)
            a.buttons["probe.change"].tap()
            a.buttons["probe.revert"].tap()
            a.buttons["probe.release"].tap()
            let finished = NSPredicate(format: "label == 'Propose changes'")
            expectation(for: finished, evaluatedWith: a.buttons["correction.confirm"])
            waitForExpectations(timeout: 8)
            XCTAssertTrue(a.staticTexts["probe.counts"].label.contains("confirm=0"), arg)
            a.terminate()
        }
    }
}
