import Foundation

/// A UTC instant at millisecond precision, in the Gregorian years 0001...9999.
public struct Instant: Hashable, Comparable, Sendable, Codable {
    public static let minimumMillisecondsSince1970: Int64 = -62_135_596_800_000
    public static let maximumMillisecondsSince1970: Int64 = 253_402_300_799_999

    public let millisecondsSince1970: Int64

    public init?(millisecondsSince1970: Int64) {
        guard (Self.minimumMillisecondsSince1970...Self.maximumMillisecondsSince1970)
            .contains(millisecondsSince1970) else { return nil }
        self.millisecondsSince1970 = millisecondsSince1970
    }

    /// Floors fractional milliseconds toward the past, including before 1970.
    public init?(date: Date) {
        let milliseconds = (date.timeIntervalSince1970 * 1_000).rounded(.down)
        guard milliseconds.isFinite,
              milliseconds >= Double(Self.minimumMillisecondsSince1970),
              milliseconds <= Double(Self.maximumMillisecondsSince1970) else { return nil }
        self.init(millisecondsSince1970: Int64(milliseconds))
    }

    public static func < (lhs: Self, rhs: Self) -> Bool {
        lhs.millisecondsSince1970 < rhs.millisecondsSince1970
    }

    public init(from decoder: Decoder) throws {
        let container = try decoder.singleValueContainer()
        let text = try container.decode(String.self)
        guard let milliseconds = Self.parseWireValue(text),
              let value = Instant(millisecondsSince1970: milliseconds) else {
            throw DecodingError.dataCorruptedError(
                in: container,
                debugDescription: "Expected a valid UTC timestamp with exactly three fractional digits."
            )
        }
        self = value
    }

    public func encode(to encoder: Encoder) throws {
        var container = encoder.singleValueContainer()
        try container.encode(wireValue)
    }

    var wireValue: String {
        let dayMilliseconds: Int64 = 86_400_000
        // Swift division truncates toward zero, so adjust negative remainders.
        var days = millisecondsSince1970 / dayMilliseconds
        var withinDay = millisecondsSince1970 % dayMilliseconds
        if withinDay < 0 {
            days -= 1
            withinDay += dayMilliseconds
        }
        let (year, month, day) = Self.civilDate(daysSince1970: days)
        let hour = withinDay / 3_600_000
        let minute = withinDay / 60_000 % 60
        let second = withinDay / 1_000 % 60
        let millisecond = withinDay % 1_000
        return "\(Self.pad(year, 4))-\(Self.pad(month, 2))-\(Self.pad(day, 2))T"
            + "\(Self.pad(hour, 2)):\(Self.pad(minute, 2)):\(Self.pad(second, 2)).\(Self.pad(millisecond, 3))Z"
    }

    static func parseWireValue(_ text: String) -> Int64? {
        let bytes = Array(text.utf8)
        guard bytes.count == 24,
              bytes[4] == 45, bytes[7] == 45, bytes[10] == 84,
              bytes[13] == 58, bytes[16] == 58, bytes[19] == 46, bytes[23] == 90 else { return nil }

        func number(_ range: Range<Int>) -> Int64? {
            var result: Int64 = 0
            for index in range {
                let byte = bytes[index]
                guard (48...57).contains(byte) else { return nil }
                result = result * 10 + Int64(byte - 48)
            }
            return result
        }

        guard let year = number(0..<4), let month = number(5..<7), let day = number(8..<10),
              let hour = number(11..<13), let minute = number(14..<16), let second = number(17..<19),
              let millisecond = number(20..<23), (1...9999).contains(year), (1...12).contains(month),
              (0...23).contains(hour), (0...59).contains(minute), (0...59).contains(second) else { return nil }
        let leap = year % 4 == 0 && (year % 100 != 0 || year % 400 == 0)
        let daysInMonth: [Int64] = [31, leap ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
        guard (1...daysInMonth[Int(month - 1)]).contains(day) else { return nil }

        let days = daysSince1970(year: year, month: month, day: day)
        return days * 86_400_000 + hour * 3_600_000 + minute * 60_000 + second * 1_000 + millisecond
    }

    private static func pad(_ number: Int64, _ width: Int) -> String {
        let digits = String(number)
        return String(repeating: "0", count: width - digits.count) + digits
    }

    // Proleptic Gregorian civil-date conversion, independent of locale and time zone.
    private static func daysSince1970(year: Int64, month: Int64, day: Int64) -> Int64 {
        let y = year - (month <= 2 ? 1 : 0)
        let era = y / 400
        let yearOfEra = y - era * 400
        let shiftedMonth = month + (month > 2 ? -3 : 9)
        let dayOfYear = (153 * shiftedMonth + 2) / 5 + day - 1
        let dayOfEra = yearOfEra * 365 + yearOfEra / 4 - yearOfEra / 100 + dayOfYear
        return era * 146_097 + dayOfEra - 719_468
    }

    private static func civilDate(daysSince1970: Int64) -> (Int64, Int64, Int64) {
        let z = daysSince1970 + 719_468
        let era = z / 146_097
        let dayOfEra = z - era * 146_097
        let yearOfEra = (dayOfEra - dayOfEra / 1_460 + dayOfEra / 36_524 - dayOfEra / 146_096) / 365
        var year = yearOfEra + era * 400
        let dayOfYear = dayOfEra - (365 * yearOfEra + yearOfEra / 4 - yearOfEra / 100)
        let shiftedMonth = (5 * dayOfYear + 2) / 153
        let day = dayOfYear - (153 * shiftedMonth + 2) / 5 + 1
        let month = shiftedMonth + (shiftedMonth < 10 ? 3 : -9)
        year += month <= 2 ? 1 : 0
        return (year, month, day)
    }
}
