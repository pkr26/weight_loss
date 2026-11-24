import Foundation
import NavigationCheckSuite

@main
struct NavigationCheckRunner {
    @MainActor
    static func main() async {
        let result = await NavigationCheckSuite().run()
        for failure in result.failures {
            print("FAIL: " + failure)
        }
        print("Navigation checks: \(result.passedScenarios) scenarios passed, \(result.assertions) assertions, \(result.failures.count) failures")
        print("Synthetic navigation and UI-dismissal receipt checks only; no SwiftUI/iOS/device/clinical/health-record persistence verification.")
        exit(result.failures.isEmpty ? 0 : 1)
    }
}
