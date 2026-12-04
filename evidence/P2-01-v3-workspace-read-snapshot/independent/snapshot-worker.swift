import DomainTypes
import Foundation
import ProtectedLocalStore

private struct ProbeFailure: Error, CustomStringConvertible {
    let description: String
    init(_ description: String) { self.description = description }
}

private func verify(_ result: Bool, _ label: String) throws {
    guard result else { throw ProbeFailure(label) }
}

private func uuid(_ number: Int) throws -> UUID {
    let text = String(format: "00000000-0000-4000-8000-%012llx", Int64(number))
    guard let value = UUID(uuidString: text) else { throw ProbeFailure("test UUID") }
    return value
}

private func mutation(_ identity: GuestWorkspaceIdentity, command: Int, record: Int,
                      timestamp: Int64, payload: String) throws -> GuestLocalMutation {
    guard let commandID = try CommandID(rawValue: uuid(command)),
          let recordID = try RecordID(rawValue: uuid(record)),
          let instant = Instant(millisecondsSince1970: timestamp) else { throw ProbeFailure("test inputs") }
    return GuestLocalMutation(metadata: LocalCommandMetadata(workspaceID: identity.workspaceID,
        commandID: commandID, deviceID: identity.deviceID, occurredAt: instant, deliveryScope: .localOnly),
        recordID: recordID, payload: Data(payload.utf8))
}

private func commands(_ owner: FencedGuestRepositoryV3) throws -> [GuestLocalMutation] {
    [try mutation(owner.identity, command: 1, record: 40, timestamp: 18000, payload: "synthetic-original"),
     try mutation(owner.identity, command: 2, record: 90, timestamp: 28000, payload: "synthetic-second"),
     try mutation(owner.identity, command: 3, record: 40, timestamp: 8000, payload: "synthetic-updated"),
     try mutation(owner.identity, command: 4, record: 90, timestamp: 1000, payload: "synthetic-recovered")]
}

private func verifyEmpty(_ owner: FencedGuestRepositoryV3) async throws {
    let snapshot = try await owner.readSnapshot()
    try verify(snapshot.workspaceID == owner.identity.workspaceID && snapshot.revision == nil && snapshot.records.isEmpty,
               "empty snapshot")
}

private func verifySnapshot(_ owner: FencedGuestRepositoryV3, expected: [GuestLocalMutation], revisions: [Int64],
                            latest: Int64) async throws -> GuestWorkspaceReadSnapshot {
    let snapshot = try await owner.readSnapshot()
    try verify(snapshot.workspaceID == owner.identity.workspaceID, "snapshot workspace")
    try verify(snapshot.revision == latest, "workspace revision")
    try verify(snapshot.records.map(\.recordID) == expected.map(\.recordID), "ordered latest identities")
    try verify(snapshot.records.map(\.revision) == revisions, "ordered latest revisions")
    try verify(snapshot.records.map(\.updatedAt) == expected.map(\.metadata.occurredAt), "stored event time")
    try verify(snapshot.records.map(\.payload) == expected.map(\.payload), "stored opaque payload")
    try verify(snapshot.records.allSatisfy { $0.workspaceID == owner.identity.workspaceID && $0.schemaVersion == 1 },
               "record workspace and schema")
    return snapshot
}

@main struct SnapshotProbe {
    static func main() async throws {
        let args = CommandLine.arguments
        try verify(args.count == 4, "mode locator workspace")
        guard let device = try DeviceID(rawValue: uuid(99)) else { throw ProbeFailure("device") }
        let lifecycle = try V3WorkspaceLifecycle(syntheticRoot: URL(fileURLWithPath: args[2], isDirectory: true),
            syntheticWorkspaceRoot: URL(fileURLWithPath: args[3], isDirectory: true), deviceID: device,
            protectionCheck: { _ in })
        let mode = args[1]
        if mode == "fenced-reopen" {
            do {
                let reopened = try lifecycle.openExistingWorkspace()
                _ = try await reopened.readSnapshot()
                throw ProbeFailure("fenced workspace published a snapshot")
            } catch V3WorkspaceLifecycleError.fenced { }
            let status = try lifecycle.inspectResetIntent()
            try verify(try status == .recorded(operationID: uuid(100)), "durable reset-intent marker")
            print("PASS fenced-reopen")
            return
        }
        let owner = try mode == "create" ? lifecycle.createFreshWorkspace() : lifecycle.openExistingWorkspace()
        let operations = try commands(owner)
        switch mode {
        case "create", "reopen-empty":
            try await verifyEmpty(owner)
        case "populate":
            try await verifyEmpty(owner)
            for (index, operation) in operations.prefix(3).enumerated() {
                let outcome = try await owner.apply(operation)
                try verify(outcome.status == .applied && outcome.revision == Int64(index + 1), "seed receipt")
            }
            let before = try await verifySnapshot(owner, expected: [operations[1], operations[2]], revisions: [2, 3], latest: 3)
            let rolledBack = try mutation(owner.identity, command: 80, record: 320, timestamp: 15000, payload: "synthetic-rollback")
            do {
                _ = try await owner.apply(rolledBack, injecting: .beforeSave)
                throw ProbeFailure("injected pre-save failure succeeded")
            } catch GuestRepositoryError.unavailable { }
            try verify(try await owner.readSnapshot() == before, "rolled back records and clock stay invisible")
        case "reopen-replay":
            let before = try await verifySnapshot(owner, expected: [operations[1], operations[2]], revisions: [2, 3], latest: 3)
            let duplicate = try await owner.apply(operations[0])
            try verify(duplicate.status == .alreadyApplied && duplicate.revision == 1, "old replay receipt")
            try verify(try await owner.readSnapshot() == before, "old replay preserves latest snapshot")
            let conflict = try mutation(owner.identity, command: 1, record: 40, timestamp: 18000, payload: "synthetic-conflict")
            do {
                _ = try await owner.apply(conflict)
                throw ProbeFailure("conflicting replay succeeded")
            } catch GuestRepositoryError.conflictingCommand { }
            try verify(try await owner.readSnapshot() == before, "conflicting replay preserves snapshot")
        case "indeterminate":
            do {
                _ = try await owner.apply(operations[3], injecting: .afterSave)
                throw ProbeFailure("injected post-save failure succeeded")
            } catch GuestRepositoryError.indeterminate { }
            do {
                _ = try await owner.readSnapshot()
                throw ProbeFailure("invalidated owner published snapshot")
            } catch GuestRepositoryError.unavailable { }
        case "recover":
            let before = try await verifySnapshot(owner, expected: [operations[2], operations[3]], revisions: [3, 4], latest: 4)
            let duplicate = try await owner.apply(operations[3])
            try verify(duplicate.status == .alreadyApplied && duplicate.revision == 4, "recovered receipt")
            try verify(try await owner.readSnapshot() == before, "recovered replay preserves snapshot")
        case "fence":
            _ = try await verifySnapshot(owner, expected: [operations[2], operations[3]], revisions: [3, 4], latest: 4)
            try await owner.recordResetIntent(operationID: uuid(100))
            do {
                _ = try await owner.readSnapshot()
                throw ProbeFailure("fenced owner published snapshot")
            } catch FencedGuestRepositoryError.fenced { }
        default:
            throw ProbeFailure("unknown mode")
        }
        print("PASS \(mode) workspace=\(owner.identity.workspaceID.rawValue.uuidString)")
    }
}
