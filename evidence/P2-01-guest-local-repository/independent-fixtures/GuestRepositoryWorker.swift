import Darwin
import DomainTypes
import Foundation
@testable import ProtectedLocalStore

func emit(_ text: String) { FileHandle.standardOutput.write(Data((text + "\n").utf8)) }
func uuid(_ n: Int) -> UUID { UUID(uuidString: String(format: "00000000-0000-4000-8000-%012llx", UInt64(n)))! }
func identity(_ w: Int = 1, _ d: Int = 2) -> GuestWorkspaceIdentity {
    GuestWorkspaceIdentity(workspaceID: WorkspaceID(rawValue: uuid(w))!, deviceID: DeviceID(rawValue: uuid(d))!)
}
func recordID(_ n: Int) -> RecordID { RecordID(rawValue: uuid(n))! }
func mutation(_ n: Int, record: Int, text: String) -> GuestLocalMutation {
    let metadata = LocalCommandMetadata(workspaceID: identity().workspaceID, commandID: CommandID(rawValue: uuid(n))!,
                                        deviceID: identity().deviceID, occurredAt: Instant(millisecondsSince1970: 1_700_000_000_000 + Int64(n))!,
                                        deliveryScope: .localOnly)
    return GuestLocalMutation(metadata: metadata, recordID: recordID(record), payload: Data(text.utf8))
}
func open(_ root: URL, _ mode: GuestRepositoryOpenMode, _ id: GuestWorkspaceIdentity = identity(), allowsSave: Bool = true) throws -> GuestLocalRepository {
    try GuestLocalRepository(syntheticDirectory: root, identity: id, mode: mode, allowsSave: allowsSave, protectionCheck: { _ in })
}
func auditPreflight(_ root: URL) throws {
    let parent = root.deletingLastPathComponent().appendingPathComponent("GuestRepositoryPreflight", isDirectory: true)
    let fm = FileManager.default
    guard let iterator = fm.enumerator(at: parent, includingPropertiesForKeys: nil) else { fatalError("missing preflight") }
    var count = 0
    var absentProtection = 0
    for case let item as URL in iterator {
        var info = stat()
        guard lstat(item.path, &info) == 0, info.st_uid == getuid() else { fatalError("preflight ownership") }
        let fresh = URL(fileURLWithPath: item.path, isDirectory: (info.st_mode & S_IFMT) == S_IFDIR)
        guard try fresh.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup == true else { fatalError("preflight backup exclusion") }
        if try fm.attributesOfItem(atPath: item.path)[.protectionKey] == nil { absentProtection += 1 }
        count += 1
    }
    guard count > 0 else { fatalError("empty preflight") }
    emit("PREFLIGHT_OWNER_AND_EXCLUSION_CHECKED|items=\(count)|nil-protection=\(absentProtection)")
}

@main struct GuestRepositoryWorker {
    static func main() async throws {
        let args = CommandLine.arguments
        guard args.count == 3 else { fatalError("mode and synthetic root required") }
        let mode = args[1]
        let root = URL(fileURLWithPath: args[2], isDirectory: true)
        switch mode {
        case "prepare-synthetic-attributes":
            let fm = FileManager.default
            let items = [root] + (try fm.contentsOfDirectory(at: root, includingPropertiesForKeys: nil))
            for item in items {
                var target = URL(fileURLWithPath: item.path, isDirectory: item == root)
                var values = URLResourceValues()
                values.isExcludedFromBackup = true
                try target.setResourceValues(values)
            }
            emit("SYNTHETIC_ATTRIBUTES_PREPARED")
        case "create-hold-crash":
            let repo = try open(root, .createFresh)
            let a = try await repo.apply(mutation(101, record: 3, text: "A"))
            let b = try await repo.apply(mutation(102, record: 4, text: "B"))
            guard a.record.revision == 1, b.record.revision == 2 else { fatalError("revision sequence") }
            do { _ = try await repo.apply(mutation(103, record: 3, text: "C"), injecting: .afterSave); fatalError("missing indeterminate") }
            catch GuestRepositoryError.indeterminate {}
            do { _ = try await repo.read(recordID(3)); fatalError("indeterminate actor reused") }
            catch GuestRepositoryError.unavailable {}
            emit("POST_SAVE_INDETERMINATE_LOCK_HELD")
            try await Task.sleep(for: .seconds(15))
            _ = kill(getpid(), SIGKILL)
            fatalError("SIGKILL failed")
        case "expect-busy":
            do { _ = try open(root, .openExisting); fatalError("live store opened") }
            catch GuestRepositoryError.busy { emit("EXPECTED_BUSY") }
        case "recover-and-apply":
            let repo = try open(root, .openExisting)
            let c = try await repo.apply(mutation(103, record: 3, text: "C"))
            guard c.replayed, c.record.revision == 3, c.record.payload == Data("C".utf8) else { fatalError("post-save replay") }
            let a = try await repo.apply(mutation(101, record: 3, text: "A"))
            guard a.replayed, a.record.revision == 1, a.record.payload == Data("A".utf8) else { fatalError("original replay") }
            let b = try await repo.read(recordID(4))
            guard b?.revision == 2, b?.payload == Data("B".utf8) else { fatalError("B not retained") }
            let d = try await repo.apply(mutation(104, record: 5, text: "D"))
            guard !d.replayed, d.record.revision == 4 else { fatalError("revision not durable") }
            emit("CRASH_REPLAY_AND_GLOBAL_REVISION_PASSED")
        case "expect-workspace-mismatch", "expect-device-mismatch":
            let wrong = mode == "expect-workspace-mismatch" ? identity(9, 2) : identity(1, 9)
            do { _ = try open(root, .openExisting, wrong); fatalError("wrong identity opened") }
            catch GuestRepositoryError.identityMismatch { emit("EXPECTED_IDENTITY_MISMATCH") }
        case "actual-save-failure":
            let audit = root.deletingLastPathComponent().appendingPathComponent("actual-save-checks")
            try Data().write(to: audit)
            let repo = try GuestLocalRepository(syntheticDirectory: root, identity: identity(), mode: .openExisting, allowsSave: false, protectionCheck: { item in
                let handle = try FileHandle(forWritingTo: audit)
                defer { try? handle.close() }
                try handle.seekToEnd()
                try handle.write(contentsOf: Data((item.lastPathComponent + "\n").utf8))
            })
            let before = Set(try FileManager.default.contentsOfDirectory(atPath: root.path))
            try Data().write(to: audit)
            do { _ = try await repo.apply(mutation(105, record: 5, text: "E")); fatalError("read-only save succeeded") }
            catch GuestRepositoryError.indeterminate {}
            let after = Set(try FileManager.default.contentsOfDirectory(atPath: root.path))
            let checked = try String(contentsOf: audit, encoding: .utf8).split(separator: "\n").map(String.init)
            for name in after {
                if name.hasPrefix("GuestRepository.sqlite") {
                    guard checked.filter({ $0 == name }).count >= (before.contains(name) ? 2 : 1) else { fatalError("sidecar not rechecked after save error") }
                }
                let fresh = URL(fileURLWithPath: root.appendingPathComponent(name).path)
                guard try fresh.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup == true else { fatalError("backup exclusion missing after save error") }
            }
            do { _ = try await repo.read(recordID(5)); fatalError("invalidated actor reused") }
            catch GuestRepositoryError.unavailable {}
            emit("ACTUAL_SAVE_FAILURE_INDETERMINATE_SIDECARS_RECHECKED")
        case "verify-after-save-failure":
            let repo = try open(root, .openExisting)
            let d = try await repo.read(recordID(5))
            guard d?.revision == 4, d?.payload == Data("D".utf8) else { fatalError("prior record lost") }
            let e = try await repo.apply(mutation(105, record: 5, text: "E"))
            guard !e.replayed, e.record.revision == 5 else { fatalError("failed receipt was persisted") }
            let replay = try await repo.apply(mutation(105, record: 5, text: "E"))
            guard replay.replayed, replay.record == e.record else { fatalError("replay lost") }
            emit("FAILED_SAVE_ROLLBACK_AND_RECONCILIATION_PASSED")
        case "expect-corrupt-read":
            let repo = try open(root, .openExisting)
            do { _ = try await repo.read(recordID(3)); fatalError("inconsistent store returned a record") }
            catch GuestRepositoryError.invalidState { emit("INCONSISTENT_READ_REJECTED") }
            catch GuestRepositoryError.unavailable { emit("INCONSISTENT_READ_REJECTED") }
        case "expect-corrupt-replay":
            let repo = try open(root, .openExisting)
            do { _ = try await repo.apply(mutation(101, record: 3, text: "A")); fatalError("inconsistent store replayed a receipt") }
            catch GuestRepositoryError.invalidState { emit("INCONSISTENT_REPLAY_REJECTED") }
            catch GuestRepositoryError.unavailable { emit("INCONSISTENT_REPLAY_REJECTED") }
        case "audit-preflight":
            try auditPreflight(root)
        default: fatalError("unknown mode")
        }
    }
}
