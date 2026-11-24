import Foundation

public enum StudyReceiptDecodeError: Error { case unsupportedVersion, invalidShape }

/// The entire study-only storage schema. Never add health records or private drafts here.
public struct StudyDismissalReceipt: Codable, Equatable, Sendable {
    public let schemaVersion: Int
    public let generation: UUID
    public let returnCardDismissed: Bool

    public init(generation: UUID, returnCardDismissed: Bool) {
        schemaVersion = 1
        self.generation = generation
        self.returnCardDismissed = returnCardDismissed
    }

    private enum CodingKeys: String, CodingKey { case schemaVersion, generation, returnCardDismissed }
    private struct AnyKey: CodingKey {
        let stringValue: String
        var intValue: Int? {
            nil
        }

        init?(stringValue: String) {
            self.stringValue = stringValue
        }

        init?(intValue _: Int) {
            nil
        }
    }

    public init(from decoder: any Decoder) throws {
        let all = try decoder.container(keyedBy: AnyKey.self)
        guard Set(all.allKeys.map(\.stringValue)) == ["schemaVersion", "generation", "returnCardDismissed"] else {
            throw StudyReceiptDecodeError.invalidShape
        }
        let values = try decoder.container(keyedBy: CodingKeys.self)
        let version = try values.decode(Int.self, forKey: .schemaVersion)
        guard version <= 1 else { throw StudyReceiptDecodeError.unsupportedVersion }
        guard version == 1 else { throw StudyReceiptDecodeError.invalidShape }
        schemaVersion = version
        generation = try values.decode(UUID.self, forKey: .generation)
        returnCardDismissed = try values.decode(Bool.self, forKey: .returnCardDismissed)
    }
}
