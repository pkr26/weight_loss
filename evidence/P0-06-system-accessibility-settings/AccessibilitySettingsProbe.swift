import Foundation
import UIKit

// This modifier is appended to the app source only in the simulator test archive.
@MainActor
struct AccessibilitySettingsProbe: ViewModifier {
    @Environment(\.legibilityWeight) private var legibilityWeight
    @Environment(\.accessibilityDifferentiateWithoutColor) private var differentiateWithoutColor
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    private struct Snapshot: Encodable {
        let testCase: String
        let boldText: Bool
        let differentiateWithoutColor: Bool
        let reduceMotion: Bool
        let swiftUIBoldText: Bool
        let swiftUIDifferentiateWithoutColor: Bool
        let swiftUIReduceMotion: Bool
    }

    func body(content: Content) -> some View {
        content.onAppear {
            let testCases = ["stock", "bold", "differentiate", "motion", "combined", "restored"]
            guard let testCase = ProcessInfo.processInfo.environment["P0_ACCESSIBILITY_SETTINGS_CASE"],
                  testCases.contains(testCase),
                  let cache = FileManager.default.urls(for: .cachesDirectory, in: .userDomainMask).first
            else { return }

            let snapshot = Snapshot(
                testCase: testCase,
                boldText: UIAccessibility.isBoldTextEnabled,
                differentiateWithoutColor: UIAccessibility.shouldDifferentiateWithoutColor,
                reduceMotion: UIAccessibility.isReduceMotionEnabled,
                swiftUIBoldText: legibilityWeight == .bold,
                swiftUIDifferentiateWithoutColor: differentiateWithoutColor,
                swiftUIReduceMotion: reduceMotion
            )
            do {
                let encoder = JSONEncoder()
                encoder.outputFormatting = [.sortedKeys]
                let bytes = try encoder.encode(snapshot)
                try bytes.write(to: cache.appendingPathComponent("p0-accessibility-\(testCase).json"), options: .atomic)
            } catch {
                assertionFailure("Could not capture simulator accessibility settings: \(error)")
            }
        }
    }
}
