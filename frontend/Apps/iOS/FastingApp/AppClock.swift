import DomainTypes
import Foundation
import SwiftUI

/// The app supplies platform time at its composition boundary.
struct SystemClock: DomainTypes.Clock {
    func now() -> Instant {
        guard let instant = Instant(date: Date()) else {
            preconditionFailure("System time is outside the supported timestamp range.")
        }
        return instant
    }
}

private struct AppClockKey: EnvironmentKey {
    static let defaultValue: any DomainTypes.Clock = SystemClock()
}

extension EnvironmentValues {
    var appClock: any DomainTypes.Clock {
        get { self[AppClockKey.self] }
        set { self[AppClockKey.self] = newValue }
    }
}
