import SwiftUI

@main
struct FixtureApp: App {
    let environment = ProcessInfo.processInfo.environment
    var body: some Scene {
        WindowGroup {
            DesignTokenPreview()
                .preferredColorScheme(environment["FIXTURE_DARK"] == "1" ? .dark : .light)
                .environment(\.dynamicTypeSize, environment["FIXTURE_ACCESSIBILITY"] == "1" ? .accessibility5 : .large)
        }
    }
}
