import Foundation

/// A Gregorian reporting date written as `YYYY-MM-DD` in years 0001...9999.
public struct DayKey: RawRepresentable, Hashable, Comparable, Sendable, Codable {
    public let rawValue: String

    public init?(rawValue: String) {
        guard rawValue.utf8.count == 10,
              Instant.parseWireValue(rawValue + "T00:00:00.000Z") != nil else { return nil }
        self.rawValue = rawValue
    }

    /// Finds the local date using the reporting zone's offset at the recorded instant.
    public init?(containing instant: Instant, reportingTimeZone: TimeZone) {
        let date = Date(timeIntervalSince1970: Double(instant.millisecondsSince1970) / 1_000)
        let offset = Int64(reportingTimeZone.secondsFromGMT(for: date)) * 1_000
        guard let localWallTime = Instant(millisecondsSince1970: instant.millisecondsSince1970 + offset) else {
            return nil
        }
        self.rawValue = String(localWallTime.wireValue.prefix(10))
    }

    public static func < (lhs: Self, rhs: Self) -> Bool {
        lhs.rawValue < rhs.rawValue
    }

    public init(from decoder: Decoder) throws {
        let container = try decoder.singleValueContainer()
        guard let value = Self(rawValue: try container.decode(String.self)) else {
            throw DecodingError.dataCorruptedError(in: container, debugDescription: "Expected a valid Gregorian day.")
        }
        self = value
    }

    public func encode(to encoder: Encoder) throws {
        var container = encoder.singleValueContainer()
        try container.encode(rawValue)
    }
}
