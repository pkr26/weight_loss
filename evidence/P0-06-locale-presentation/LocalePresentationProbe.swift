import Foundation
import SwiftUI
import UIKit

// Installed only in the archived simulator test build.
@MainActor
struct LocalePresentationProbe: ViewModifier {
    @Environment(\.locale) private var viewLocale
    @Environment(\.layoutDirection) private var direction

    private struct Observation: Encodable {
        let configuration: String
        let locale: String
        let viewLocale: String
        let layoutDirection: String
        let uiKitDirection: String
        let activeTimeZone: String
        let decimalSeparator: String?
        let measurementSystem: String
        let hourCycle: String
        let firstWeekday: String
        let fixtureInstant: TimeInterval
        let fixtureZone: String
        let formattedTime: String
        let decimalExample: String
        let doubleLengthRequested: Bool
    }

    func body(content: Content) -> some View {
        content.onAppear {
            guard let configuration = ProcessInfo.processInfo.environment["P0_LOCALE_CONFIGURATION"],
                  ["stock", "metric", "expanded", "rtl"].contains(configuration),
                  let cache = FileManager.default.urls(for: .cachesDirectory, in: .userDomainMask).first,
                  let fixtureZone = TimeZone(identifier: "America/Phoenix"),
                  let instant = ISO8601DateFormatter().date(from: "2026-11-14T22:37:00Z")
            else { return }
            let locale = Locale.current
            let formatter = DateFormatter()
            formatter.locale = locale
            formatter.timeZone = fixtureZone
            formatter.setLocalizedDateFormatFromTemplate("jmm")
            let measurementSystem: String
            switch locale.measurementSystem {
            case .metric: measurementSystem = "metric"
            case .us: measurementSystem = "us"
            default: measurementSystem = "other"
            }
            let snapshot = Observation(
                configuration: configuration,
                locale: locale.identifier,
                viewLocale: viewLocale.identifier,
                layoutDirection: direction == .rightToLeft ? "rtl" : "ltr",
                uiKitDirection: UIApplication.shared.userInterfaceLayoutDirection == .rightToLeft ? "rtl" : "ltr",
                activeTimeZone: TimeZone.current.identifier,
                decimalSeparator: locale.decimalSeparator,
                measurementSystem: measurementSystem,
                hourCycle: String(describing: locale.hourCycle),
                firstWeekday: String(describing: locale.firstDayOfWeek),
                fixtureInstant: instant.timeIntervalSince1970,
                fixtureZone: fixtureZone.identifier,
                formattedTime: formatter.string(from: instant),
                decimalExample: (Decimal(15) / 10).formatted(.number.locale(locale)),
                doubleLengthRequested: UserDefaults.standard.bool(forKey: "NSDoubleLocalizedStrings")
            )
            do {
                let encoder = JSONEncoder()
                encoder.outputFormatting = [.sortedKeys]
                let bytes = try encoder.encode(snapshot)
                try bytes.write(to: cache.appendingPathComponent("p0-locale-\(configuration).json"), options: .atomic)
            } catch {
                assertionFailure("Could not save simulator locale observation: \(error)")
            }
        }
    }
}
