import Foundation

/// Canonical units from the data contract; display-unit conversion is separate.
public enum CanonicalUnit: String, Codable, Sendable {
    case kilogram = "kg"
    case metre = "m"
    case fraction = "1"
    case kilocalorie = "kcal"
    case gram = "g"
    case millilitre = "mL"
    case count = "count"
    case countPerMinute = "count/min"
    case millimolesPerLitre = "mmol/L"
    case second = "s"
}

/// Associates a domain dimension with its canonical wire unit.
public protocol QuantityDimension: Sendable {
    static var canonicalUnit: CanonicalUnit { get }
}

public enum QuantityDimensions {
    public enum BodyMass: QuantityDimension { public static let canonicalUnit = CanonicalUnit.kilogram }
    public enum Length: QuantityDimension { public static let canonicalUnit = CanonicalUnit.metre }
    public enum BodyFatFraction: QuantityDimension { public static let canonicalUnit = CanonicalUnit.fraction }
    public enum Energy: QuantityDimension { public static let canonicalUnit = CanonicalUnit.kilocalorie }
    public enum NutrientMass: QuantityDimension { public static let canonicalUnit = CanonicalUnit.gram }
    public enum WaterVolume: QuantityDimension { public static let canonicalUnit = CanonicalUnit.millilitre }
    public enum Steps: QuantityDimension { public static let canonicalUnit = CanonicalUnit.count }
    public enum HeartRate: QuantityDimension { public static let canonicalUnit = CanonicalUnit.countPerMinute }
    public enum Concentration: QuantityDimension { public static let canonicalUnit = CanonicalUnit.millimolesPerLitre }
    public enum Duration: QuantityDimension { public static let canonicalUnit = CanonicalUnit.second }
}

/// An exact numeric(20,6)-compatible value in a dimension's canonical unit.
/// Metric-specific ranges, provenance, and missingness belong to the owning record.
public struct Quantity<Dimension: QuantityDimension>: Equatable, Sendable, Codable {
    public let value: Decimal
    private let canonicalValue: String

    public var unit: CanonicalUnit { Dimension.canonicalUnit }

    /// Parses a nonlocalized decimal without rounding or losing precision.
    public init?(decimalString: String) {
        guard let canonical = Self.canonicalize(decimalString),
              let decimal = Decimal(string: canonical, locale: Locale(identifier: "en_US_POSIX")),
              !decimal.isNaN else { return nil }
        value = decimal
        canonicalValue = canonical
    }

    /// Adds canonical quantities exactly, returning nil if the sum is out of range.
    public func adding(_ other: Self) -> Self? {
        var lhs = value
        var rhs = other.value
        var sum = Decimal()
        guard NSDecimalAdd(&sum, &lhs, &rhs, .bankers) == .noError else { return nil }
        return Self(decimalString: NSDecimalString(&sum, Locale(identifier: "en_US_POSIX")))
    }

    private enum CodingKeys: String, CodingKey { case value, unit }

    public init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        let unit = try container.decode(CanonicalUnit.self, forKey: .unit)
        guard unit == Dimension.canonicalUnit else {
            throw DecodingError.dataCorruptedError(
                forKey: .unit, in: container, debugDescription: "Unit does not match the required dimension."
            )
        }
        let text = try container.decode(String.self, forKey: .value)
        guard let quantity = Self(decimalString: text) else {
            throw DecodingError.dataCorruptedError(
                forKey: .value, in: container, debugDescription: "Expected an exact decimal with at most six fractional digits."
            )
        }
        self = quantity
    }

    public func encode(to encoder: Encoder) throws {
        var container = encoder.container(keyedBy: CodingKeys.self)
        try container.encode(canonicalValue, forKey: .value)
        try container.encode(Dimension.canonicalUnit, forKey: .unit)
    }

    private static func canonicalize(_ text: String) -> String? {
        let bytes = Array(text.utf8)
        guard !bytes.isEmpty, bytes.count <= 64 else { return nil }
        let negative = bytes.first == 45
        let unsigned = negative ? bytes.dropFirst() : bytes[...]
        let parts = unsigned.split(separator: 46, omittingEmptySubsequences: false)
        guard (1...2).contains(parts.count), !parts[0].isEmpty,
              parts.allSatisfy({ $0.allSatisfy { (48...57).contains($0) } }),
              parts.count == 1 || (!parts[1].isEmpty && parts[1].count <= 6) else { return nil }
        let significantInteger = parts[0].drop(while: { $0 == 48 })
        guard significantInteger.count <= 14 else { return nil }
        let integer = significantInteger.isEmpty ? "0" : String(decoding: significantInteger, as: UTF8.self)
        let fraction = parts.count == 2 ? String(decoding: parts[1], as: UTF8.self) : ""
        let paddedFraction = fraction + String(repeating: "0", count: 6 - fraction.count)
        let nonzero = integer != "0" || paddedFraction.contains(where: { $0 != "0" })
        return (negative && nonzero ? "-" : "") + integer + "." + paddedFraction
    }
}
