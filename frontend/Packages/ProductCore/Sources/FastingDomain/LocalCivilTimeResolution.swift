import DomainTypes
import Foundation

public enum LocalCivilTimeError: Error, Equatable, Sendable {
    case unsupportedYear
    case invalidCivilTime
    case unknownTimeZone
    case unsupportedOffset
    case invalidSelection
    case selectionDoesNotMatchInput
    case timeZoneRulesChanged
    case unavailable
}

/// Gregorian wall-clock fields, without an implied zone or occurrence.
/// This bounded foundation supports civil years 1800...2100 and seconds 0...59.
public struct LocalCivilTime: Equatable, Sendable {
    public let year: Int, month: Int, day: Int, hour: Int, minute: Int, second: Int, millisecond: Int
    fileprivate let nominalUTC: Instant

    public init(year: Int, month: Int, day: Int, hour: Int, minute: Int, second: Int, millisecond: Int) throws {
        guard (1800...2100).contains(year) else { throw LocalCivilTimeError.unsupportedYear }
        guard (1...12).contains(month), (1...31).contains(day), (0...23).contains(hour),
              (0...59).contains(minute), (0...59).contains(second), (0...999).contains(millisecond) else {
            throw LocalCivilTimeError.invalidCivilTime
        }
        func padded(_ value: Int, _ width: Int) -> String {
            let text = String(value)
            return String(repeating: "0", count: max(0, width - text.count)) + text
        }
        let canonical = "\(padded(year, 4))-\(padded(month, 2))-\(padded(day, 2))T\(padded(hour, 2)):\(padded(minute, 2)):\(padded(second, 2)).\(padded(millisecond, 3))Z"
        do {
            nominalUTC = try JSONDecoder().decode(Instant.self, from: JSONEncoder().encode(canonical))
        } catch { throw LocalCivilTimeError.invalidCivilTime }
        self.year = year; self.month = month; self.day = day; self.hour = hour
        self.minute = minute; self.second = second; self.millisecond = millisecond
    }
}

/// A supported, exact offset/instant pair. It is not an automatic selection.
public struct LocalCivilTimeCandidate: Equatable, Sendable {
    fileprivate let instant: Instant
    /// Seconds east of UTC, including historical sub-minute offsets.
    public let utcOffsetSeconds: Int
    fileprivate init(instant: Instant, offset: Int) { self.instant = instant; self.utcOffsetSeconds = offset }
}

/// Explicitly selected wall time, named zone, offset, rules version and instant.
/// This value does not persist a correction or authorize a clock-review action.
public struct LocalCivilTimeSelection: Equatable, Sendable {
    public let civilTime: LocalCivilTime
    public let timeZoneIdentifier: String
    public let timeZoneDataVersion: String
    public let utcOffsetSeconds: Int
    private let candidate: LocalCivilTimeCandidate
    private let offered: [LocalCivilTimeCandidate]
    init(civilTime: LocalCivilTime, zone: String, version: String, candidate: LocalCivilTimeCandidate,
         offered: [LocalCivilTimeCandidate]) {
        self.civilTime = civilTime; self.timeZoneIdentifier = zone; self.timeZoneDataVersion = version
        self.utcOffsetSeconds = candidate.utcOffsetSeconds; self.candidate = candidate; self.offered = offered
    }
    /// Re-resolves against current input and zone rules before returning an
    /// instant. Run off the UI thread; this does not authorize persistence.
    public func confirmedInstant(for current: LocalCivilTime, timeZoneIdentifier zone: String) throws -> Instant {
        guard current == civilTime, zone == timeZoneIdentifier else { throw LocalCivilTimeError.selectionDoesNotMatchInput }
        guard timeZoneDataVersion == NSTimeZone.timeZoneDataVersion else { throw LocalCivilTimeError.timeZoneRulesChanged }
        let refreshed = try LocalCivilTimeResolver.resolve(current, timeZoneIdentifier: zone)
        guard refreshed.timeZoneDataVersion == timeZoneDataVersion, refreshed.candidates == offered else {
            throw LocalCivilTimeError.timeZoneRulesChanged
        }
        return candidate.instant
    }
}

/// Supported matches, ordered by instant. The list is not a claim about
/// offsets outside the documented range; even one match requires a choice.
public struct LocalCivilTimeResolution: Equatable, Sendable {
    public let civilTime: LocalCivilTime
    public let timeZoneIdentifier: String
    public let timeZoneDataVersion: String
    public let candidates: [LocalCivilTimeCandidate]
    public var hasSupportedOccurrence: Bool { !candidates.isEmpty }

    fileprivate init(civilTime: LocalCivilTime, zone: String, version: String, candidates: [LocalCivilTimeCandidate]) {
        self.civilTime = civilTime; self.timeZoneIdentifier = zone; self.timeZoneDataVersion = version; self.candidates = candidates
    }
    /// Caller explicitly selects an offered offset, even when only one exists.
    /// Rechecks the rules version and candidate before returning a selection.
    public func selecting(utcOffsetSeconds: Int) throws -> LocalCivilTimeSelection {
        guard LocalCivilTimeResolver.supportedOffsets.contains(utcOffsetSeconds) else { throw LocalCivilTimeError.unsupportedOffset }
        guard timeZoneDataVersion == NSTimeZone.timeZoneDataVersion else { throw LocalCivilTimeError.timeZoneRulesChanged }
        guard let candidate = candidates.first(where: { $0.utcOffsetSeconds == utcOffsetSeconds }) else { throw LocalCivilTimeError.invalidSelection }
        guard let zone = TimeZone(identifier: timeZoneIdentifier),
              LocalCivilTimeResolver.matches(candidate, civil: civilTime, zone: zone) else { throw LocalCivilTimeError.timeZoneRulesChanged }
        return LocalCivilTimeSelection(civilTime: civilTime, zone: timeZoneIdentifier, version: timeZoneDataVersion,
                                       candidate: candidate, offered: candidates)
    }
}

public enum LocalCivilTimeResolver {
    /// Explicit product bounds, not a claim that every timezone offset on the
    /// platform must lie within them. Offsets outside this range are unsupported.
    public static let supportedOffsets = -89_999...93_599

    /// Exhaustively tests every supported whole-second UTC offset; no hourly
    /// sampling or first/last repeated-time assumption is used. Empty means
    /// nonexistent OR unsupported. Call off the UI thread and debounce edits.
    public static func resolve(_ civil: LocalCivilTime, timeZoneIdentifier: String) throws -> LocalCivilTimeResolution {
        guard let zone = TimeZone(identifier: timeZoneIdentifier) else { throw LocalCivilTimeError.unknownTimeZone }
        let version = NSTimeZone.timeZoneDataVersion
        guard !version.isEmpty else { throw LocalCivilTimeError.unavailable }
        var matches: [LocalCivilTimeCandidate] = []
        for offset in supportedOffsets {
            let delta = Int64(offset) * 1_000
            let (milliseconds, overflow) = civil.nominalUTC.millisecondsSince1970.subtractingReportingOverflow(delta)
            guard !overflow, let instant = Instant(millisecondsSince1970: milliseconds) else { continue }
            let date = Date(timeIntervalSince1970: Double(milliseconds) / 1_000)
            guard zone.secondsFromGMT(for: date) == offset else { continue }
            let candidate = LocalCivilTimeCandidate(instant: instant, offset: offset)
            guard Self.matches(candidate, civil: civil, zone: zone) else { throw LocalCivilTimeError.unavailable }
            matches.append(candidate)
        }
        guard version == NSTimeZone.timeZoneDataVersion else { throw LocalCivilTimeError.timeZoneRulesChanged }
        matches.sort { $0.instant < $1.instant }
        return LocalCivilTimeResolution(civilTime: civil, zone: timeZoneIdentifier, version: version, candidates: matches)
    }
    fileprivate static func matches(_ candidate: LocalCivilTimeCandidate, civil: LocalCivilTime, zone: TimeZone) -> Bool {
        let date = Date(timeIntervalSince1970: Double(candidate.instant.millisecondsSince1970) / 1_000)
        guard zone.secondsFromGMT(for: date) == candidate.utcOffsetSeconds else { return false }
        let (nominal, overflow) = candidate.instant.millisecondsSince1970.addingReportingOverflow(Int64(candidate.utcOffsetSeconds) * 1_000)
        guard !overflow, nominal == civil.nominalUTC.millisecondsSince1970 else { return false }
        var calendar = Calendar(identifier: .gregorian); calendar.timeZone = zone
        let parts = calendar.dateComponents([.year, .month, .day, .hour, .minute, .second], from: date)
        return parts.year == civil.year && parts.month == civil.month && parts.day == civil.day &&
            parts.hour == civil.hour && parts.minute == civil.minute && parts.second == civil.second
    }
}
