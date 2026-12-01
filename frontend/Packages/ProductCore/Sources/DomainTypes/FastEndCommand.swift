import Foundation

private struct WireValidationMarker: Sendable {}

private let wireValidationKey = CodingUserInfoKey(rawValue: "DomainTypes.strictFastEndJSON")!

/// Reject duplicate decoded object keys before Foundation discards their spelling/order.
/// The wire profile has only shallow objects; cap nesting of untrusted input.
struct UniqueKeyScanner {
    private let bytes: [UInt8]
    private var index = 0

    init(_ data: Data) { bytes = Array(data) }

    mutating func validate() throws {
        try scanValue(depth: 0)
        skipWhitespace()
        guard index == bytes.count else { throw invalidJSON() }
    }

    private mutating func scanValue(depth: Int) throws {
        guard depth <= 64 else { throw invalidJSON() }
        skipWhitespace()
        guard index < bytes.count else { throw invalidJSON() }
        switch bytes[index] {
        case 123: try scanObject(depth: depth)
        case 91: try scanArray(depth: depth)
        case 34: _ = try scanString(decode: false)
        default:
            let start = index
            while index < bytes.count, ![9, 10, 13, 32, 44, 93, 125].contains(bytes[index]) {
                index += 1
            }
            guard index > start else { throw invalidJSON() }
        }
    }

    private mutating func scanObject(depth: Int) throws {
        index += 1
        skipWhitespace()
        if consume(125) { return }
        // Swift String equality folds canonically equivalent Unicode; JSON member
        // identity follows the exact decoded scalar sequence, as in Python.
        var keys: Set<[UInt8]> = []
        while true {
            skipWhitespace()
            guard index < bytes.count, bytes[index] == 34,
                  let key = try scanString(decode: true), keys.insert(Array(key.utf8)).inserted else {
                throw invalidJSON()
            }
            skipWhitespace()
            guard consume(58) else { throw invalidJSON() }
            try scanValue(depth: depth + 1)
            skipWhitespace()
            if consume(125) { return }
            guard consume(44) else { throw invalidJSON() }
        }
    }

    private mutating func scanArray(depth: Int) throws {
        index += 1
        skipWhitespace()
        if consume(93) { return }
        while true {
            try scanValue(depth: depth + 1)
            skipWhitespace()
            if consume(93) { return }
            guard consume(44) else { throw invalidJSON() }
        }
    }

    private mutating func scanString(decode: Bool) throws -> String? {
        let start = index
        index += 1
        while index < bytes.count {
            switch bytes[index] {
            case 34:
                index += 1
                guard decode else { return nil }
                do {
                    return try JSONDecoder().decode(String.self, from: Data(bytes[start..<index]))
                } catch {
                    throw invalidJSON()
                }
            case 92:
                index += 2
            default:
                index += 1
            }
        }
        throw invalidJSON()
    }

    private mutating func skipWhitespace() {
        while index < bytes.count, [9, 10, 13, 32].contains(bytes[index]) { index += 1 }
    }

    private mutating func consume(_ byte: UInt8) -> Bool {
        guard index < bytes.count, bytes[index] == byte else { return false }
        index += 1
        return true
    }

    private func invalidJSON() -> DecodingError {
        .dataCorrupted(.init(codingPath: [], debugDescription: "Invalid JSON or duplicate object key."))
    }
}

private struct AnyWireKey: CodingKey {
    let stringValue: String
    let intValue: Int? = nil
    init?(stringValue: String) { self.stringValue = stringValue }
    init?(intValue: Int) { return nil }
}

private func requireStrictContext(_ decoder: Decoder) throws {
    guard decoder.userInfo[wireValidationKey] is WireValidationMarker else {
        throw DecodingError.dataCorrupted(.init(codingPath: decoder.codingPath,
            debugDescription: "Use FastEndCommand.decodeJSON to validate JSON number types."))
    }
}

private func rejectUnknownKeys(_ decoder: Decoder, allowed: Set<String>) throws {
    let container = try decoder.container(keyedBy: AnyWireKey.self)
    guard container.allKeys.allSatisfy({ allowed.contains($0.stringValue) }) else {
        throw DecodingError.dataCorrupted(.init(codingPath: decoder.codingPath,
            debugDescription: "Unexpected field in fast-end contract."))
    }
}

/// A nonnegative server revision; zero denotes an unacknowledged creation.
public struct ServerRevision: RawRepresentable, Equatable, Hashable, Sendable {
    public let rawValue: Int64

    public init?(rawValue: Int64) {
        guard rawValue >= 0 else { return nil }
        self.rawValue = rawValue
    }
}

public enum FastEndPrecondition: Equatable, Sendable, Codable {
    case revision(ServerRevision)
    case afterCommand(CommandID)

    private enum CodingKeys: String, CodingKey { case kind, revision, commandID = "command_id" }

    public init(from decoder: Decoder) throws {
        try requireStrictContext(decoder)
        let container = try decoder.container(keyedBy: CodingKeys.self)
        switch try container.decode(String.self, forKey: .kind) {
        case "revision":
            try rejectUnknownKeys(decoder, allowed: ["kind", "revision"])
            let rawValue = try container.decode(Int64.self, forKey: .revision)
            guard let revision = ServerRevision(rawValue: rawValue) else {
                throw DecodingError.dataCorruptedError(forKey: .revision, in: container,
                                                        debugDescription: "Revision must be nonnegative.")
            }
            self = .revision(revision)
        case "after_command":
            try rejectUnknownKeys(decoder, allowed: ["kind", "command_id"])
            self = .afterCommand(try container.decode(CommandID.self, forKey: .commandID))
        default:
            throw DecodingError.dataCorruptedError(forKey: .kind, in: container,
                                                    debugDescription: "Unknown precondition kind.")
        }
    }

    public func encode(to encoder: Encoder) throws {
        var container = encoder.container(keyedBy: CodingKeys.self)
        switch self {
        case .revision(let revision):
            try container.encode("revision", forKey: .kind)
            try container.encode(revision.rawValue, forKey: .revision)
        case .afterCommand(let commandID):
            try container.encode("after_command", forKey: .kind)
            try container.encode(commandID, forKey: .commandID)
        }
    }
}

public enum FastEndReason: String, Codable, Sendable {
    case goal, choseToEat, wellbeing, correction, other

    public init(from decoder: Decoder) throws {
        do {
            let container = try decoder.singleValueContainer()
            guard let value = try? container.decode(String.self), let reason = Self(rawValue: value) else {
                throw DecodingError.dataCorrupted(.init(codingPath: [], debugDescription: "Invalid fast-end reason."))
            }
            self = reason
        } catch {
            throw DecodingError.dataCorrupted(.init(codingPath: [], debugDescription: "Invalid fast-end reason."))
        }
    }
}

public struct FastEndPayload: Equatable, Sendable, Codable {
    public let endAt: Instant
    public let endReason: FastEndReason?

    public init(endAt: Instant, endReason: FastEndReason? = nil) {
        self.endAt = endAt
        self.endReason = endReason
    }

    private enum CodingKeys: String, CodingKey { case endAt = "end_at", endReason = "end_reason" }

    public init(from decoder: Decoder) throws {
        do {
            try rejectUnknownKeys(decoder, allowed: ["end_at", "end_reason"])
            let container = try decoder.container(keyedBy: CodingKeys.self)
            endAt = try container.decode(Instant.self, forKey: .endAt)
            endReason = container.contains(.endReason) ? try container.decode(FastEndReason.self, forKey: .endReason) : nil
        } catch {
            throw DecodingError.dataCorrupted(.init(codingPath: [], debugDescription: "Invalid fast-end payload."))
        }
    }

    public func encode(to encoder: Encoder) throws {
        var container = encoder.container(keyedBy: CodingKeys.self)
        try container.encode(endAt, forKey: .endAt)
        try container.encodeIfPresent(endReason, forKey: .endReason)
    }
}

/// The proposed fast.end wire shape; decoding does not authorize or execute a command.
/// Use `decodeJSON(_:)`, not a generic JSONDecoder, to preserve strict integer-token validation.
public struct FastEndCommand: Equatable, Sendable, Codable {
    public let commandID: CommandID
    public let deviceID: DeviceID
    public let accountGeneration: AccountGeneration
    public let aggregateID: RecordID
    public let occurredAt: Instant
    public let precondition: FastEndPrecondition
    public let payload: FastEndPayload

    public init(commandID: CommandID, deviceID: DeviceID, accountGeneration: AccountGeneration,
                aggregateID: RecordID, occurredAt: Instant, precondition: FastEndPrecondition,
                payload: FastEndPayload) {
        self.commandID = commandID
        self.deviceID = deviceID
        self.accountGeneration = accountGeneration
        self.aggregateID = aggregateID
        self.occurredAt = occurredAt
        self.precondition = precondition
        self.payload = payload
    }

    /// Validates integer JSON tokens before Codable, which otherwise accepts `1.0` as `1`.
    public static func decodeJSON(_ data: Data) throws -> FastEndCommand {
        do {
            return try decodeValidatedJSON(data)
        } catch {
            // Never expose rejected wire values or Foundation parser diagnostics.
            throw DecodingError.dataCorrupted(.init(codingPath: [], debugDescription: "Invalid fast-end JSON."))
        }
    }

    private static func decodeValidatedJSON(_ data: Data) throws -> FastEndCommand {
        var scanner = UniqueKeyScanner(data)
        try scanner.validate()
        guard let object = try JSONSerialization.jsonObject(with: data) as? [String: Any] else {
            throw DecodingError.dataCorrupted(.init(codingPath: [], debugDescription: "Expected a JSON object."))
        }
        func isIntegerToken(_ value: Any?) -> Bool {
            guard let number = value as? NSNumber, CFGetTypeID(number) != CFBooleanGetTypeID() else { return false }
            return !["f", "d"].contains(String(cString: number.objCType))
        }
        guard isIntegerToken(object["schema_version"]) else {
            throw DecodingError.dataCorrupted(.init(codingPath: [], debugDescription: "Schema version must be an integer token."))
        }
        if let precondition = object["precondition"] as? [String: Any],
           precondition["kind"] as? String == "revision", !isIntegerToken(precondition["revision"]) {
            throw DecodingError.dataCorrupted(.init(codingPath: [], debugDescription: "Revision must be an integer token."))
        }
        let decoder = JSONDecoder()
        decoder.userInfo[wireValidationKey] = WireValidationMarker()
        return try decoder.decode(FastEndCommand.self, from: data)
    }

    private enum CodingKeys: String, CodingKey {
        case commandID = "command_id", deviceID = "device_id", accountGeneration = "account_generation"
        case type, aggregateType = "aggregate_type", aggregateID = "aggregate_id", schemaVersion = "schema_version"
        case occurredAt = "occurred_at", precondition, payload
    }

    public init(from decoder: Decoder) throws {
        try requireStrictContext(decoder)
        try rejectUnknownKeys(decoder, allowed: ["command_id", "device_id", "account_generation", "type",
                                                "aggregate_type", "aggregate_id", "schema_version", "occurred_at",
                                                "precondition", "payload"])
        let container = try decoder.container(keyedBy: CodingKeys.self)
        guard try container.decode(String.self, forKey: .type) == "fast.end",
              try container.decode(String.self, forKey: .aggregateType) == "fast_session",
              try container.decode(Int64.self, forKey: .schemaVersion) == 1 else {
            throw DecodingError.dataCorrupted(.init(codingPath: decoder.codingPath,
                debugDescription: "Unexpected fast-end type, aggregate, or schema version."))
        }
        commandID = try container.decode(CommandID.self, forKey: .commandID)
        deviceID = try container.decode(DeviceID.self, forKey: .deviceID)
        accountGeneration = try container.decode(AccountGeneration.self, forKey: .accountGeneration)
        aggregateID = try container.decode(RecordID.self, forKey: .aggregateID)
        occurredAt = try container.decode(Instant.self, forKey: .occurredAt)
        precondition = try container.decode(FastEndPrecondition.self, forKey: .precondition)
        payload = try container.decode(FastEndPayload.self, forKey: .payload)
    }

    public func encode(to encoder: Encoder) throws {
        var container = encoder.container(keyedBy: CodingKeys.self)
        try container.encode(commandID, forKey: .commandID)
        try container.encode(deviceID, forKey: .deviceID)
        try container.encode(accountGeneration, forKey: .accountGeneration)
        try container.encode("fast.end", forKey: .type)
        try container.encode("fast_session", forKey: .aggregateType)
        try container.encode(aggregateID, forKey: .aggregateID)
        try container.encode(1, forKey: .schemaVersion)
        try container.encode(occurredAt, forKey: .occurredAt)
        try container.encode(precondition, forKey: .precondition)
        try container.encode(payload, forKey: .payload)
    }
}
