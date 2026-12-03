import XCTest
@testable import FastingApp

final class MedsPreferenceModelTests: XCTestCase {
    @MainActor
    func testSavedPreferenceLoadsInAnotherModel() async {
        let store = InMemoryMedsPreferenceStore(enabled: false)
        let model = MedsPreferenceModel(store: store)

        await model.load()
        XCTAssertEqual(model.state, .ready)
        XCTAssertFalse(model.enabled)

        await model.change(to: true)
        XCTAssertEqual(model.state, .ready)
        XCTAssertTrue(model.enabled)

        let reloaded = MedsPreferenceModel(store: store)
        await reloaded.load()
        XCTAssertEqual(reloaded.state, .ready)
        XCTAssertTrue(reloaded.enabled)
    }

    @MainActor
    func testFailedSaveKeepsThePreviouslyLoadedValue() async {
        let store = InMemoryMedsPreferenceStore(enabled: true, rejectsSaves: true)
        let model = MedsPreferenceModel(store: store)

        await model.load()
        XCTAssertEqual(model.state, .ready)
        XCTAssertTrue(model.enabled)

        await model.change(to: false)
        XCTAssertEqual(model.state, .unavailable)
        XCTAssertTrue(model.enabled)
        let storedValue = await store.load()
        XCTAssertTrue(storedValue)
    }
}

private actor InMemoryMedsPreferenceStore: MedsPreferenceStoring {
    private enum SaveError: Error { case unavailable }

    private var enabled: Bool
    private let rejectsSaves: Bool

    init(enabled: Bool, rejectsSaves: Bool = false) {
        self.enabled = enabled
        self.rejectsSaves = rejectsSaves
    }

    func load() -> Bool { enabled }

    func save(_ enabled: Bool) throws {
        guard !rejectsSaves else { throw SaveError.unavailable }
        self.enabled = enabled
    }
}
