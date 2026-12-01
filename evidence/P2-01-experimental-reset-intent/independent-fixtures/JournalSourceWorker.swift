import Darwin
import DomainTypes
import Foundation
@testable import ProtectedLocalStore

func emit(_ text: String) { FileHandle.standardOutput.write(Data((text + "\n").utf8)) }
func uuid(_ n: Int) -> UUID { UUID(uuidString: String(format: "00000000-0000-4000-8000-%012llx", UInt64(n)))! }
func identity(_ w: Int = 1, _ d: Int = 2) -> GuestWorkspaceIdentity {
    GuestWorkspaceIdentity(workspaceID: WorkspaceID(rawValue: uuid(w))!, deviceID: DeviceID(rawValue: uuid(d))!)
}
func rid(_ n: Int) -> RecordID { RecordID(rawValue: uuid(n))! }
func text(_ n: Int) -> String {
    switch n {
    case 101: return "historical-private-payload-never-in-v2-receipt-A-7251"
    case 102: return "current-record-B-4619"
    case 103: return "current-record-C-9328"
    case 104: return "current-record-D-3984"
    default: return "current-record-E-5620"
    }
}
func mutation(_ n: Int, record: Int, workspace: Int = 1, device: Int = 2) -> GuestLocalMutation {
    let meta = LocalCommandMetadata(workspaceID: identity(workspace).workspaceID, commandID: CommandID(rawValue: uuid(n))!,
        deviceID: identity(workspace, device).deviceID, occurredAt: Instant(millisecondsSince1970: 1_723_456_789_000 + Int64(n))!, deliveryScope: .localOnly)
    return GuestLocalMutation(metadata: meta, recordID: rid(record), payload: Data(text(n).utf8))
}
func open(_ root: URL, _ mode: GuestRepositoryOpenMode, _ id: GuestWorkspaceIdentity = identity(), allowsSave: Bool = true) throws -> GuestLocalRepository {
    try GuestLocalRepository(syntheticDirectory: root, identity: id, mode: mode, allowsSave: allowsSave, protectionCheck: { _ in })
}

@main struct JournalSourceWorker {
    static func main() async throws {
        let args = CommandLine.arguments
        guard args.count == 3 else { fatalError("mode and synthetic root required") }
        let mode = args[1], root = URL(fileURLWithPath: args[2], isDirectory: true)
        switch mode {
        case "prepare-attributes":
            let items = [root] + (try FileManager.default.contentsOfDirectory(at: root, includingPropertiesForKeys: nil))
            for item in items {
                var target = URL(fileURLWithPath: item.path, isDirectory: item == root)
                var values = URLResourceValues(); values.isExcludedFromBackup = true; try target.setResourceValues(values)
            }
            emit("SYNTHETIC_ATTRIBUTES_PREPARED")
        case "expect-v1-open-refused":
            do { _ = try open(root, .openExisting); fatalError("V1 opened as V2") }
            catch GuestRepositoryError.unsupportedVersion { emit("V1_OPEN_REJECTED") }
        case "expect-v1-sibling-refused":
            do { _ = try open(root, .createFresh); fatalError("V2 created beside V1") }
            catch GuestRepositoryError.unsupportedVersion { emit("V1_SIBLING_CREATION_REJECTED") }
            catch GuestRepositoryError.invalidState { emit("V1_SIBLING_CREATION_REJECTED") }
            catch GuestRepositoryError.unavailable { emit("V1_SIBLING_CREATION_REJECTED") }
        case "open-check":
            let repo = try open(root, .openExisting)
            let existing = try await repo.read(rid(3))
            guard existing?.payload == Data(text(101).utf8) else { fatalError("synthetic record missing") }
            emit("REPOSITORY_STILL_OPENABLE")
        case "seed-live-hold":
            let repo = try open(root, .createFresh)
            let applied = try await repo.apply(mutation(101, record: 3))
            guard applied.status == .applied else { fatalError("synthetic seed failed") }
            emit("LIVE_STORE_LOCK_HELD")
            try await Task.sleep(for: .seconds(30))
            emit("HOLDER_EXITING")
        case "seed-other-device":
            let repo = try open(root, .createFresh, identity(1, 9))
            let applied = try await repo.apply(mutation(101, record: 3, device: 9))
            guard applied.status == .applied else { fatalError("synthetic seed failed") }
            emit("OTHER_DEVICE_SEED_COMPLETED")
        case "seed-other-workspace":
            let repo = try open(root, .createFresh, identity(9, 2))
            let applied = try await repo.apply(mutation(101, record: 3, workspace: 9))
            guard applied.status == .applied else { fatalError("synthetic seed failed") }
            emit("OTHER_WORKSPACE_SEED_COMPLETED")
        case "seed-and-exit":
            let repo = try open(root, .createFresh)
            let applied = try await repo.apply(mutation(101, record: 3))
            guard applied.status == .applied else { fatalError("synthetic seed failed") }
            emit("SEED_PROCESS_COMPLETED")
        case "create-hold-crash":
            let repo = try open(root, .createFresh)
            let a = try await repo.apply(mutation(101, record: 3)), b = try await repo.apply(mutation(102, record: 4))
            guard a.status == .applied, a.revision == 1, b.status == .applied, b.revision == 2 else { fatalError("first revisions") }
            do { _ = try await repo.apply(mutation(103, record: 3), injecting: .afterSave); fatalError("missing indeterminate") }
            catch GuestRepositoryError.indeterminate {}
            do { _ = try await repo.read(rid(3)); fatalError("invalidated actor reused") }
            catch GuestRepositoryError.unavailable {}
            emit("POST_SAVE_INDETERMINATE_LOCK_HELD")
            try await Task.sleep(for: .seconds(15)); _ = kill(getpid(), SIGKILL); fatalError("SIGKILL failed")
        case "expect-busy":
            do { _ = try open(root, .openExisting); fatalError("live store opened") }
            catch GuestRepositoryError.busy { emit("EXPECTED_BUSY") }
        case "recover-and-apply":
            let repo = try open(root, .openExisting)
            let c = try await repo.apply(mutation(103, record: 3)), a = try await repo.apply(mutation(101, record: 3))
            guard c.status == .alreadyApplied, c.revision == 3, a.status == .alreadyApplied, a.revision == 1 else { fatalError("replay failed") }
            let current = try await repo.read(rid(3))
            guard current?.payload == Data(text(103).utf8), current?.revision == 3 else { fatalError("current record not current") }
            let d = try await repo.apply(mutation(104, record: 5))
            guard d.status == .applied, d.revision == 4 else { fatalError("revision not durable") }
            emit("CRASH_REPLAY_AND_CURRENT_RECORD_PASSED")
        case "expect-identity-mismatch":
            do { _ = try open(root, .openExisting, identity(9, 2)); fatalError("wrong identity opened") }
            catch GuestRepositoryError.identityMismatch { emit("EXPECTED_IDENTITY_MISMATCH") }
        case "actual-save-failure":
            let audit = root.deletingLastPathComponent().appendingPathComponent("actual-save-checks")
            try Data().write(to: audit)
            let repo = try GuestLocalRepository(syntheticDirectory: root, identity: identity(), mode: .openExisting, allowsSave: false, protectionCheck: { item in
                let handle = try FileHandle(forWritingTo: audit); defer { try? handle.close() }
                try handle.seekToEnd(); try handle.write(contentsOf: Data((item.lastPathComponent + "\n").utf8))
            })
            let before = Set(try FileManager.default.contentsOfDirectory(atPath: root.path)); try Data().write(to: audit)
            do { _ = try await repo.apply(mutation(105, record: 5)); fatalError("read-only save succeeded") }
            catch GuestRepositoryError.indeterminate {}
            let after = Set(try FileManager.default.contentsOfDirectory(atPath: root.path))
            let checked = try String(contentsOf: audit, encoding: .utf8).split(separator: "\n").map(String.init)
            for name in after where name.hasPrefix("GuestRepository.sqlite") {
                guard checked.filter({ $0 == name }).count >= (before.contains(name) ? 2 : 1) else { fatalError("sidecar not rechecked") }
            }
            emit("ACTUAL_SAVE_FAILURE_INDETERMINATE_SIDECARS_RECHECKED")
        case "verify-after-save-failure":
            let repo = try open(root, .openExisting)
            let d = try await repo.read(rid(5)); guard d?.revision == 4, d?.payload == Data(text(104).utf8) else { fatalError("prior record lost") }
            let e = try await repo.apply(mutation(105, record: 5)), replay = try await repo.apply(mutation(105, record: 5))
            guard e.status == .applied, e.revision == 5, replay.status == .alreadyApplied, replay.revision == 5 else { fatalError("failed save reconciliation") }
            emit("FAILED_SAVE_ROLLBACK_AND_RECONCILIATION_PASSED")
        case "expect-corrupt-read":
            let repo = try open(root, .openExisting)
            do { _ = try await repo.read(rid(3)); fatalError("corrupt store returned content") }
            catch GuestRepositoryError.invalidState { emit("INCONSISTENT_READ_REJECTED") }
            catch GuestRepositoryError.unavailable { emit("INCONSISTENT_READ_REJECTED") }
        case "expect-corrupt-replay":
            let repo = try open(root, .openExisting)
            do { _ = try await repo.apply(mutation(101, record: 3)); fatalError("corrupt store replayed") }
            catch GuestRepositoryError.invalidState { emit("INCONSISTENT_REPLAY_REJECTED") }
            catch GuestRepositoryError.unavailable { emit("INCONSISTENT_REPLAY_REJECTED") }
        default: fatalError("unknown mode")
        }
    }
}
