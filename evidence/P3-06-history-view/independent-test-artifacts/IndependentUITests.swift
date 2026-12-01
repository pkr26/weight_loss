import XCTest
@MainActor final class IndependentUITests: XCTestCase {
    override func setUpWithError() throws { continueAfterFailure = false }
    private func app(_ args: [String] = []) -> XCUIApplication { let a = XCUIApplication(); a.launchArguments = args; a.launch(); return a }
    private func open(_ a: XCUIApplication, row: Int) { let r = a.buttons["history.row.\(row)"]; XCTAssertTrue(r.waitForExistence(timeout: 8), a.debugDescription); if !r.isHittable { a.swipeUp() }; r.tap(); XCTAssertTrue(a.buttons["correction.confirm"].waitForExistence(timeout: 5)) }
    private func choose(_ a: XCUIApplication, id: String) {
        let p = a.buttons[id]; XCTAssertTrue(p.waitForExistence(timeout: 8), a.debugDescription); if !p.isHittable { a.swipeUp() }; p.tap()
        let option = a.buttons["UTC minus, 5 hours, 0 minutes, 0 seconds"].firstMatch
        XCTAssertTrue(option.waitForExistence(timeout: 4), a.debugDescription); option.tap()
    }
    private func prepareCompleted(_ a: XCUIApplication) { open(a,row: 1); choose(a,id: "correction.start.offset"); choose(a,id: "correction.finish.offset") }
    private func startHeld(_ a: XCUIApplication) {
        prepareCompleted(a); let b = a.buttons["correction.confirm"]; if !b.isHittable { a.swipeUp() }; XCTAssertTrue(b.isEnabled); b.tap()
        expectation(for: NSPredicate(format: "label CONTAINS 'entered=true'"), evaluatedWith: a.staticTexts["probe.counts"]); waitForExpectations(timeout: 6)
    }
    func testEmpty() { let a = app(["--empty"]); XCTAssertTrue(a.staticTexts["history.empty"].waitForExistence(timeout: 5)); XCTAssertFalse(a.buttons["history.end"].exists); XCTAssertEqual(a.buttons.matching(identifier: "history.row.0").count, 0) }
    func testOrderSelectionAndProposal() {
        let a = app(); let first = a.buttons["history.row.0"], second = a.buttons["history.row.1"], third = a.buttons["history.row.2"]
        XCTAssertTrue(first.waitForExistence(timeout: 5)); XCTAssertTrue(second.exists); XCTAssertTrue(third.exists)
        print("ROWS: \(first.label) | \(second.label) | \(third.label)")
        XCTAssertGreaterThanOrEqual(first.frame.height, 44); XCTAssertTrue(first.label.contains("UTC"));
        XCTAssertTrue(first.label.contains("In progress")); XCTAssertTrue(first.label.contains("16:34")); XCTAssertTrue(second.label.contains("14:34")); XCTAssertTrue(third.label.contains("12:34"))
        prepareCompleted(a); let confirm = a.buttons["correction.confirm"]; if !confirm.isHittable { a.swipeUp() }; confirm.tap()
        XCTAssertTrue(a.staticTexts["history.submitted"].waitForExistence(timeout: 8))
        XCTAssertTrue(a.staticTexts["probe.counts"].label.contains("proposals=1 selected=B"))
        XCTAssertTrue(a.staticTexts["history.submitted"].label.contains("proposed"))
        a.buttons["history.back"].tap(); XCTAssertTrue(a.buttons["history.row.1"].exists)
    }
    func testCancelReturnsToList() { let a = app(); open(a,row: 1); let cancel = a.buttons["correction.cancel"]; if !cancel.isHittable { a.swipeUp() }; cancel.tap(); XCTAssertTrue(a.buttons["history.row.1"].waitForExistence(timeout: 5)); XCTAssertTrue(a.staticTexts["probe.counts"].label.contains("proposals=0")) }
    func testActiveEndFromCompletedAndLatestAfterChange() {
        let a = app(["--change-active"]); open(a,row: 1); a.buttons["probe.change"].tap()
        XCTAssertTrue(a.staticTexts["history.stale"].waitForExistence(timeout: 5)); let end = a.buttons["history.end"]; XCTAssertTrue(end.isHittable); end.tap()
        XCTAssertTrue(a.staticTexts["probe.counts"].label.contains("end=D")); XCTAssertTrue(a.staticTexts["probe.counts"].label.contains("proposals=0"))
    }
    func testStaleChangesStayLatchedAndReopen() {
        for arg in ["--change-revision", "--change-selected", "--remove-selected", "--change-workspace"] {
            let a = app([arg]); open(a,row: 1); a.buttons["probe.change"].tap(); XCTAssertTrue(a.staticTexts["history.stale"].waitForExistence(timeout: 5), arg)
            a.buttons["probe.revert"].tap(); XCTAssertTrue(a.staticTexts["history.stale"].exists, arg); a.buttons["history.back"].tap(); XCTAssertTrue(a.buttons["history.row.1"].waitForExistence(timeout: 5)); a.terminate()
        }
    }
    func testPendingConfirmInvalidatedByHistoryAndOtherInputs() {
        for arg in ["--change-revision", "--remove-selected", "--change-active", "--change-zone", "--change-observed"] {
            let a = app(["--hold-confirm",arg]); startHeld(a); a.buttons["probe.change"].tap(); a.buttons["probe.revert"].tap(); a.buttons["probe.release"].tap(); sleep(2)
            if ["--change-zone", "--change-observed"].contains(arg) {
                expectation(for: NSPredicate(format: "label == 'Propose changes'"), evaluatedWith: a.buttons["correction.confirm"]); waitForExpectations(timeout: 8)
            } else { XCTAssertTrue(a.staticTexts["history.stale"].exists) }
            XCTAssertTrue(a.staticTexts["probe.counts"].label.contains("proposals=0"), arg); a.terminate()
        }
    }
    func testPendingConfirmationRoutesEndToLatestActive() {
        let a = app(["--hold-confirm", "--change-active"]); startHeld(a)
        a.buttons["probe.change"].tap(); XCTAssertTrue(a.staticTexts["history.stale"].waitForExistence(timeout: 5))
        a.buttons["probe.release"].tap(); let end = a.buttons["history.end"]; XCTAssertTrue(end.isHittable); end.tap()
        XCTAssertTrue(a.staticTexts["probe.counts"].label.contains("end=D")); XCTAssertTrue(a.staticTexts["probe.counts"].label.contains("proposals=0"))
    }
    func testWarningDuringPendingConfirmationPreventsProposal() {
        let a = app(["--hold-confirm"]); startHeld(a); a.buttons["probe.warning"].tap(); a.buttons["probe.release"].tap()
        expectation(for: NSPredicate(format: "label == 'Propose changes'"), evaluatedWith: a.buttons["correction.confirm"]); waitForExpectations(timeout: 8)
        XCTAssertTrue(a.staticTexts["probe.counts"].label.contains("proposals=0")); XCTAssertTrue(a.buttons["correction.end"].isHittable)
        a.buttons["correction.end"].tap(); XCTAssertTrue(a.staticTexts["probe.counts"].label.contains("end=C"))
    }
    func testLargeWarningAndPinnedEnd() {
        let a = app(["--large","--dark"]); a.buttons["probe.warning"].tap(); a.buttons["probe.warning"].tap()
        let warning = a.staticTexts["history.warning"], end = a.buttons["history.end"]
        XCTAssertTrue(warning.waitForExistence(timeout: 5)); XCTAssertTrue(warning.isHittable); XCTAssertTrue(end.isHittable); XCTAssertLessThanOrEqual(warning.frame.maxY,end.frame.minY)
        let shot = XCTAttachment(screenshot: XCUIScreen.main.screenshot()); shot.name = "history-large-warning"; shot.lifetime = .keepAlways; add(shot)
        XCTAssertGreaterThanOrEqual(end.frame.height, 44)
        end.tap(); XCTAssertTrue(a.staticTexts["probe.counts"].label.contains("end=C"))
    }
    func testLargeStaleWarningAndPinnedEnd() {
        let a = app(["--large", "--dark", "--change-revision"])
        open(a,row: 0); a.buttons["probe.warning"].tap(); a.buttons["probe.change"].tap()
        XCTAssertTrue(a.staticTexts["history.stale"].waitForExistence(timeout: 5))
        let warning = a.staticTexts["history.warning"], end = a.buttons["history.end"]
        XCTAssertTrue(warning.isHittable); XCTAssertTrue(end.isHittable); XCTAssertLessThanOrEqual(warning.frame.maxY,end.frame.minY)
        let shot = XCTAttachment(screenshot: XCUIScreen.main.screenshot()); shot.name = "history-stale-large-warning"; shot.lifetime = .keepAlways; add(shot)
        end.tap(); XCTAssertTrue(a.staticTexts["probe.counts"].label.contains("end=C"))
    }
    func testThaiLocaleUsesConsistentGregorianDates() {
        let a = app(["--thai"]); let row = a.buttons["history.row.1"]; XCTAssertTrue(row.waitForExistence(timeout: 5)); let label = row.label
        print("THAI_ROW: \(label)"); XCTAssertTrue(label.contains("2024"), label)
        row.tap(); let current = a.staticTexts.matching(NSPredicate(format: "label CONTAINS '2024' AND label CONTAINS '14:34' ")).firstMatch
        XCTAssertTrue(current.waitForExistence(timeout: 5), a.debugDescription); print("THAI_CURRENT: \(current.label)")
    }
}
