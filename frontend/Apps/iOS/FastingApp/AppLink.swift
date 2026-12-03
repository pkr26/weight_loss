import Foundation

enum AppLink: Equatable {
    case foodDraft

    init?(url: URL) {
        guard url.absoluteString == "dev.local.fastingapp://open/food-draft" else { return nil }
        self = .foodDraft
    }
}

struct AppLinkDelivery: Equatable {
    // Consecutive deliveries of one URL still represent different events.
    let id = UUID()
    let link: AppLink
}
