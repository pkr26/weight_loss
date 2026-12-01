import Foundation

// Contracts/v1 requires lowercase UUIDv4 strings with the RFC 4122 variant.
private struct UUIDv4: Hashable, Sendable, Codable {
    let rawValue: UUID

    init?(rawValue: UUID) {
        let bytes = rawValue.uuid
        guard bytes.6 >> 4 == 4, bytes.8 & 0xc0 == 0x80 else { return nil }
        self.rawValue = rawValue
    }

    init(from decoder: Decoder) throws {
        let container = try decoder.singleValueContainer()
        let text = try container.decode(String.self)
        guard let uuid = UUID(uuidString: text),
              text == uuid.uuidString.lowercased(),
              let value = UUIDv4(rawValue: uuid) else {
            throw DecodingError.dataCorruptedError(
                in: container,
                debugDescription: "Expected a lowercase UUIDv4 string."
            )
        }
        self = value
    }

    func encode(to encoder: Encoder) throws {
        var container = encoder.singleValueContainer()
        try container.encode(rawValue.uuidString.lowercased())
    }
}

public struct RecordID: RawRepresentable, Hashable, Sendable, Codable {
    private let value: UUIDv4
    public var rawValue: UUID { value.rawValue }

    public init?(rawValue: UUID) {
        guard let value = UUIDv4(rawValue: rawValue) else { return nil }
        self.value = value
    }

    public init(from decoder: Decoder) throws { value = try UUIDv4(from: decoder) }
    public func encode(to encoder: Encoder) throws { try value.encode(to: encoder) }
}

public struct WorkspaceID: RawRepresentable, Hashable, Sendable, Codable {
    private let value: UUIDv4
    public var rawValue: UUID { value.rawValue }

    public init?(rawValue: UUID) {
        guard let value = UUIDv4(rawValue: rawValue) else { return nil }
        self.value = value
    }

    public init(from decoder: Decoder) throws { value = try UUIDv4(from: decoder) }
    public func encode(to encoder: Encoder) throws { try value.encode(to: encoder) }
}

public struct DeviceID: RawRepresentable, Hashable, Sendable, Codable {
    private let value: UUIDv4
    public var rawValue: UUID { value.rawValue }

    public init?(rawValue: UUID) {
        guard let value = UUIDv4(rawValue: rawValue) else { return nil }
        self.value = value
    }

    public init(from decoder: Decoder) throws { value = try UUIDv4(from: decoder) }
    public func encode(to encoder: Encoder) throws { try value.encode(to: encoder) }
}

public struct CommandID: RawRepresentable, Hashable, Sendable, Codable {
    private let value: UUIDv4
    public var rawValue: UUID { value.rawValue }

    public init?(rawValue: UUID) {
        guard let value = UUIDv4(rawValue: rawValue) else { return nil }
        self.value = value
    }

    public init(from decoder: Decoder) throws { value = try UUIDv4(from: decoder) }
    public func encode(to encoder: Encoder) throws { try value.encode(to: encoder) }
}

/// A server-issued account-data generation, distinct from local workspace identity.
public struct AccountGeneration: RawRepresentable, Hashable, Sendable, Codable {
    private let value: UUIDv4
    public var rawValue: UUID { value.rawValue }

    public init?(rawValue: UUID) {
        guard let value = UUIDv4(rawValue: rawValue) else { return nil }
        self.value = value
    }

    public init(from decoder: Decoder) throws { value = try UUIDv4(from: decoder) }
    public func encode(to encoder: Encoder) throws { try value.encode(to: encoder) }
}
