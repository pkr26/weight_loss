import Foundation

/// The intended local delivery scope of a command. This is not consent or
/// authorization to transmit it; every remote scope needs additional checks.
public enum LocalDeliveryScope: String, CaseIterable, Hashable, Sendable {
    case localOnly
    case appSync
    case externalHealthSync
    case journalSync
    case medicationSync
    case serverControl

    /// Scope alone can prohibit delivery, but cannot authorize delivery.
    public var cloudDelivery: CloudDeliveryDisposition {
        switch self {
        case .localOnly:
            return .prohibited
        case .appSync, .externalHealthSync, .journalSync, .medicationSync, .serverControl:
            return .requiresAdditionalChecks
        }
    }
}

/// A scope-level restriction, not a network, account or consent decision.
public enum CloudDeliveryDisposition: Equatable, Hashable, Sendable {
    case prohibited
    case requiresAdditionalChecks
}

/// Immutable local command context. A workspace ID is a local partition, not
/// server authorization. Guest commands do not require an account generation.
/// This type does not persist, send, or form a server command envelope.
public struct LocalCommandMetadata: Equatable, Hashable, Sendable {
    public let workspaceID: WorkspaceID
    public let commandID: CommandID
    public let deviceID: DeviceID
    public let occurredAt: Instant
    public let deliveryScope: LocalDeliveryScope

    public init(
        workspaceID: WorkspaceID,
        commandID: CommandID,
        deviceID: DeviceID,
        occurredAt: Instant,
        deliveryScope: LocalDeliveryScope
    ) {
        self.workspaceID = workspaceID
        self.commandID = commandID
        self.deviceID = deviceID
        self.occurredAt = occurredAt
        self.deliveryScope = deliveryScope
    }
}
