import DomainTypes

/// Reads nondeleted fasting sessions in a single local workspace.
public protocol FastingRepository: Sendable {
    /// Returns nil for an absent record. An unavailable read throws.
    func session(id: RecordID, in workspaceID: WorkspaceID) async throws -> FastingSession?

    /// Returns sessions overlapping the half-open UTC interval in this workspace.
    func history(overlapping interval: Range<Instant>, in workspaceID: WorkspaceID) async throws -> FastingSessionHistory
}
