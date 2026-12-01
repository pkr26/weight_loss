import Darwin
import DomainTypes
import Foundation
@testable import ProtectedLocalStore

private func emit(_ text: String) { FileHandle.standardOutput.write(Data((text + "\n").utf8)) }
private func uuid(_ n: Int) -> UUID { UUID(uuidString: String(format: "00000000-0000-4000-8000-%012llx", UInt64(n)))! }
private func identity(_ workspace: Int = 1, _ device: Int = 2) -> GuestWorkspaceIdentity {
    GuestWorkspaceIdentity(workspaceID: WorkspaceID(rawValue: uuid(workspace))!, deviceID: DeviceID(rawValue: uuid(device))!)
}
private enum TestFailure: Error { case blocked }
@main struct JournalWorker {
    static func main() throws {
        let args = CommandLine.arguments
        guard args.count == 4 else { fatalError("mode journal repository") }
        let mode = args[1], journal = URL(fileURLWithPath: args[2], isDirectory: true)
        let repository = URL(fileURLWithPath: args[3], isDirectory: true)
        let who = mode.contains("foreign") ? identity(9, 2) : (mode.contains("device") ? identity(1, 9) : identity())
        let check: @Sendable (URL) throws -> Void = { item in
            if item.lastPathComponent == "intent.pending" {
                let values = try FileManager.default.attributesOfItem(atPath: item.path)
                if (values[.size] as? NSNumber)?.uint64Value == 0 {
                    var fresh = URL(fileURLWithPath: item.path); fresh.removeCachedResourceValue(forKey: .isExcludedFromBackupKey)
                    guard (values[.posixPermissions] as? NSNumber)?.intValue == 0o600,
                          try fresh.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup == true else { throw TestFailure.blocked }
                    if mode == "reject-pending" { throw TestFailure.blocked }
                    if mode == "hold-pending" { emit("PENDING_EMPTY_LOCKS_HELD"); Thread.sleep(forTimeInterval: 20) }
                    if mode == "crash-pending" { emit("PENDING_EMPTY_LOCKS_HELD"); _ = kill(getpid(), SIGKILL); fatalError("SIGKILL failed") }
                }
            }
        }
        let boundary: @Sendable (ExperimentalResetIntentFailure) -> Void = { point in
            let shouldKill: Bool
            switch (mode, point) {
            case ("kill-create-directory", .afterDirectory), ("kill-create-lock", .afterLock),
                 ("kill-create-ready", .afterReady), ("kill-create-sync", .afterInitialDirectorySync),
                 ("kill-record-creation", .afterPendingCreation), ("kill-record-write", .afterPendingWrite),
                 ("kill-record-sync", .afterPendingSync), ("kill-record-rename", .afterRename),
                 ("kill-record-dir-sync", .afterDirectorySync): shouldKill = true
            default: shouldKill = false
            }
            if shouldKill { emit("BOUNDARY_REACHED|" + mode); _ = kill(getpid(), SIGKILL); fatalError("SIGKILL failed") }
        }
        let store = try ExperimentalResetIntentJournal(syntheticDirectory: journal, syntheticRepository: repository, identity: who, protectionCheck: check, boundary: boundary)
        do {
            switch mode {
            case "create", "create-foreign", "create-device", "kill-create-directory", "kill-create-lock", "kill-create-ready", "kill-create-sync": try store.createFresh(); emit("CREATED")
            case "inspect", "inspect-foreign", "inspect-device": emit("STATE|\(try store.inspect())")
            case "record", "record-foreign", "record-device", "reject-pending", "hold-pending", "crash-pending", "kill-record-creation", "kill-record-write", "kill-record-sync", "kill-record-rename", "kill-record-dir-sync": emit("RESULT|\(try store.recordIntent(operationID: uuid(111)))")
            case "record-other": emit("RESULT|\(try store.recordIntent(operationID: uuid(112)))")
            case "record-zero": emit("RESULT|\(try store.recordIntent(operationID: UUID(uuidString: "00000000-0000-0000-0000-000000000000")!))")
            case "record-bad-variant": emit("RESULT|\(try store.recordIntent(operationID: UUID(uuidString: "00000000-0000-4000-0000-000000000001")!))")
            case "record-v1": emit("RESULT|\(try store.recordIntent(operationID: UUID(uuidString: "123e4567-e89b-12d3-a456-426614174000")!))")
            case "create-after-directory": try store.createFresh(injecting: .afterDirectory); emit("UNEXPECTED_SUCCESS")
            case "create-after-lock": try store.createFresh(injecting: .afterLock); emit("UNEXPECTED_SUCCESS")
            case "create-after-ready": try store.createFresh(injecting: .afterReady); emit("UNEXPECTED_SUCCESS")
            case "create-after-sync": try store.createFresh(injecting: .afterInitialDirectorySync); emit("UNEXPECTED_SUCCESS")
            case "record-after-creation": _ = try store.recordIntent(operationID: uuid(111), injecting: .afterPendingCreation); emit("UNEXPECTED_SUCCESS")
            case "record-after-write": _ = try store.recordIntent(operationID: uuid(111), injecting: .afterPendingWrite); emit("UNEXPECTED_SUCCESS")
            case "record-after-sync": _ = try store.recordIntent(operationID: uuid(111), injecting: .afterPendingSync); emit("UNEXPECTED_SUCCESS")
            case "record-after-rename": _ = try store.recordIntent(operationID: uuid(111), injecting: .afterRename); emit("UNEXPECTED_SUCCESS")
            case "record-after-dir-sync": _ = try store.recordIntent(operationID: uuid(111), injecting: .afterDirectorySync); emit("UNEXPECTED_SUCCESS")
            default: fatalError("unknown test mode")
            }
        } catch { emit("ERROR|\(error)") }
    }
}
