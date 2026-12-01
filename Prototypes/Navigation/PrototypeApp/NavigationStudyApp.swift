import SwiftUI

@main
@MainActor
struct NavigationStudyApp: App {
    var body: some Scene {
        WindowGroup {
#if DEBUG
            NavigationStudyView().preferredColorScheme(studyAppearance)
#else
            NavigationStudyView()
#endif
        }
    }

#if DEBUG
    private var studyAppearance: ColorScheme? {
        ProcessInfo.processInfo.environment["NAVIGATION_STUDY_TEST_APPEARANCE"] == "dark" ? .dark : nil
    }
#endif
}
