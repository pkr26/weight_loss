import Foundation

enum AppLink: Equatable {
    case foodDraft

    static let foodDraftURL = URL(string: "dev.local.fastingapp://open/food-draft")!

    init?(url: URL) {
        guard url.absoluteString == Self.foodDraftURL.absoluteString else { return nil }
        self = .foodDraft
    }
}
