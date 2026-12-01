import AVFAudio
import CoreHaptics
import Foundation
import SwiftUI
import UIKit

// This observer is installed only in the archived simulator test build.
@MainActor
struct SilentPresentationProbe: ViewModifier {
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    private struct Snapshot: Encodable {
        let configuration: String
        let reduceMotionUIKit: Bool
        let reduceMotionSwiftUI: Bool
        let supportsHaptics: Bool
        let guestAudioSessionVolume: Float
        let locale: String
        let timeZone: String
    }

    func body(content: Content) -> some View {
        content.onAppear {
            guard let configuration = ProcessInfo.processInfo.environment["P0_SILENT_PRESENTATION_CASE"],
                  ["stock", "muted"].contains(configuration),
                  let cache = FileManager.default.urls(for: .cachesDirectory, in: .userDomainMask).first
            else { return }
            let snapshot = Snapshot(
                configuration: configuration,
                reduceMotionUIKit: UIAccessibility.isReduceMotionEnabled,
                reduceMotionSwiftUI: reduceMotion,
                supportsHaptics: CHHapticEngine.capabilitiesForHardware().supportsHaptics,
                guestAudioSessionVolume: AVAudioSession.sharedInstance().outputVolume,
                locale: Locale.current.identifier,
                timeZone: TimeZone.current.identifier
            )
            do {
                let encoder = JSONEncoder()
                encoder.outputFormatting = [.sortedKeys]
                let bytes = try encoder.encode(snapshot)
                try bytes.write(to: cache.appendingPathComponent("p0-silent-presentation.json"), options: .atomic)
            } catch {
                assertionFailure("Could not save the simulator sound and motion observation: \(error)")
            }
        }
    }
}
