
extension NavigationStudyUITests {
    func testFullKeyboardAccessWithSimulatorHID() throws {
        let settings = try enableSystemKeyboardAccess()
        let app = XCUIApplication()
        app.launch()
        do {
            let layout = app.buttons["layout.provisionalA"]
            guard layout.waitForExistence(timeout: 5) else {
                try reportUnavailable(layout, in: app)
                return
            }
            try requestHIDKeys("layout-snapshot")
            let end = app.buttons["today.endSample"]
            for step in 1 ... 8 {
                try requestHIDKeys("\(step)-tab")
                let log = XCTAttachment(string: "Layout A focus after Tab: \(layout.hasFocus)")
                log.name = "Focus query"
                log.lifetime = .keepAlways
                add(log)
                try requestHIDKeys("\(step)-space")
                if end.exists { break }
            }
            XCTAssertTrue(end.exists, "Simulator HID Tab followed by Space must open a study layout")
        } catch {
            try restoreSystemKeyboardAccess(settings, after: app)
            throw error
        }
        try restoreSystemKeyboardAccess(settings, after: app)
    }

    func testSimulatorHIDStockAndPrintableControls() throws {
        let settings = try enableSystemKeyboardAccess()
        let app = XCUIApplication()
        do {
            try requestHIDKeys("stock-snapshot")
            try requestHIDKeys("stock-tab")
            try requestHIDKeys("stock-shift-tab")
            try requestHIDKeys("stock-help")
            try requestHIDKeys("stock-escape")
            app.launch()
            try verifyPrintableKeys(in: app)
            app.terminate()
            settings.activate()
            try XCTContext.runActivity(named: "Resume from both intermediate Settings pages") { _ in
                try openSystemKeyboardAccess(settings)
                try goBackInSettings(to: "Keyboards & Typing", in: settings)
                try openSystemKeyboardAccess(settings)
                try goBackInSettings(to: "Keyboards & Typing", in: settings)
                try goBackInSettings(to: "Accessibility", in: settings)
            }
        } catch {
            try restoreSystemKeyboardAccess(settings, after: app)
            throw error
        }
        try restoreSystemKeyboardAccess(settings, after: app)
    }

    private func verifyPrintableKeys(in app: XCUIApplication) throws {
        try tap(app.buttons["layout.provisionalA"], in: app)
        let field = node(app, "study.linkInput")
        try tap(field, in: app)
        let before = try XCTUnwrap(field.value as? String)
        try requestHIDKeys("printable-a")
        let first = try XCTUnwrap(field.value as? String)
        try requestHIDKeys("printable-b")
        let second = try XCTUnwrap(field.value as? String)
        let trace = XCTAttachment(string: "Before: \(before)\nAfter HID A: \(first)\nAfter HID B: \(second)")
        trace.name = "Printable HID control"
        trace.lifetime = .keepAlways
        add(trace)
        XCTAssertEqual(before, "prototype-nav://open/history")
        XCTAssertTrue(hasInserted("a", into: before, yielding: first), "HID A must reach the active field")
        XCTAssertTrue(hasInserted("b", into: first, yielding: second), "HID B must reach the active field")
    }

    private func hasInserted(_ character: Character, into before: String, yielding after: String) -> Bool {
        guard after.count == before.count + 1 else { return false }
        return after.indices.contains { index in
            guard after[index] == character else { return false }
            var original = after
            original.remove(at: index)
            return original == before
        }
    }

    private func requestHIDKeys(_ request: String) throws {
        let folder = try FileManager.default.url(for: .cachesDirectory, in: .userDomainMask,
                                                 appropriateFor: nil, create: true)
        let sent = folder.appendingPathComponent("p0-keyboard-request-\(request)")
        let acknowledged = folder.appendingPathComponent("p0-keyboard-ack-\(request)")
        try Data().write(to: sent, options: .atomic)
        let available = XCTNSPredicateExpectation(predicate: NSPredicate { _, _ in
            FileManager.default.fileExists(atPath: acknowledged.path)
        }, object: nil)
        guard XCTWaiter.wait(for: [available], timeout: 12) == .completed else {
            XCTFail("Host failed to acknowledge simulator HID request \(request)")
            throw MissingControl.unavailable
        }
    }
}
