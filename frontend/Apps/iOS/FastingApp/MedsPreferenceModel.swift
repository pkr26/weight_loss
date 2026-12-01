import Observation

@MainActor
@Observable
final class MedsPreferenceModel {
    enum State: Equatable { case loading, ready, saving, unavailable }

    private let store: any MedsPreferenceStoring
    private var isBusy = false
    private(set) var enabled = false
    private(set) var state: State = .loading

    init(store: any MedsPreferenceStoring) {
        self.store = store
    }

    func load() async {
        guard !isBusy else { return }
        isBusy = true
        defer { isBusy = false }
        state = .loading
        do {
            enabled = try await store.load()
            state = .ready
        } catch {
            state = .unavailable
        }
    }

    func change(to newValue: Bool) async {
        guard !isBusy, state == .ready, newValue != enabled else { return }
        isBusy = true
        defer { isBusy = false }
        state = .saving
        do {
            try await store.save(newValue)
            enabled = newValue
            state = .ready
        } catch {
            state = .unavailable
        }
    }
}
