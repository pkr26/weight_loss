import Darwin
import DomainTypes
import Foundation
@testable import ProtectedLocalStore

private func emit(_ s: String) { FileHandle.standardOutput.write(Data((s + "\n").utf8)) }
private func uuid(_ n: Int) -> UUID { UUID(uuidString: String(format: "00000000-0000-4000-8000-%012llx", UInt64(n)))! }
private let device = DeviceID(rawValue: uuid(2))!
private let record = RecordID(rawValue: uuid(3))!
private actor Barrier {
    private var started = false
    private var waiter: CheckedContinuation<Void, Never>?
    func pause() async { started = true; await withCheckedContinuation { waiter = $0 } }
    func waitForEntry() async throws {
        for _ in 0..<1000 { if started { return }; try await Task.sleep(for: .milliseconds(5)) }
        throw ProbeError.timeout
    }
    func release() { waiter?.resume(); waiter = nil }
}
private enum ProbeError: Error { case timeout, unexpected }
private func mutation(_ identity: GuestWorkspaceIdentity, n: Int = 11) -> GuestLocalMutation {
    GuestLocalMutation(metadata: LocalCommandMetadata(workspaceID: identity.workspaceID, commandID: CommandID(rawValue: uuid(n))!,
         deviceID: identity.deviceID, occurredAt: Instant(millisecondsSince1970: 1_723_456_789_000 + Int64(n))!,
         deliveryScope: .localOnly), recordID: record, payload: Data("synthetic-v3-\(n)".utf8))
}
@main struct V3Worker {
    static func main() async throws {
        let a = CommandLine.arguments
        guard a.count >= 3 else { fatalError("mode root [workspace]") }
        let mode = a[1], root = URL(fileURLWithPath: a[2], isDirectory: true)
        let openMode: FencedGuestRepositoryOpenMode
        if a.count >= 4 {
            let workspace = WorkspaceID(rawValue: UUID(uuidString: a[3])!)!
            openMode = .openExistingWorkspace(workspaceID: workspace, deviceID: mode == "open-device" ? DeviceID(rawValue: uuid(9))! : device)
        } else { openMode = .createFreshWorkspace(deviceID: device) }
        let pause = Barrier()
        let barrier: @Sendable (FencedGuestOperationBoundary) async -> Void = { point in
            if mode == "barrier-" + String(describing: point) { await pause.pause() }
        }
        let intent: @Sendable (FencedGuestIntentBoundary) -> Void = { point in
            if mode == "crash-" + String(describing: point) {
                emit("INTENT_BOUNDARY|" + String(describing: point))
                _ = kill(getpid(), SIGKILL); fatalError("SIGKILL failed")
            }
        }
        let check: @Sendable (URL) throws -> Void = { item in
            if item.lastPathComponent == "reset.pending" {
                let attrs = try FileManager.default.attributesOfItem(atPath: item.path)
                if (attrs[.size] as? NSNumber)?.uint64Value == 0 {
                    var fresh = URL(fileURLWithPath: item.path); fresh.removeCachedResourceValue(forKey: .isExcludedFromBackupKey)
                    guard (attrs[.posixPermissions] as? NSNumber)?.intValue == 0o600,
                          try fresh.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup == true else { throw ProbeError.unexpected }
                    emit("EMPTY_PROTECTED_PENDING")
                    if mode == "reject-pending" { throw ProbeError.unexpected }
                }
            }
        }
        do {
            let repo = try FencedGuestRepositoryV3(syntheticRoot: root, mode: openMode,
                protectionCheck: check, barrier: barrier, intentBoundary: intent)
            emit("IDENTITY|" + repo.identity.workspaceID.rawValue.uuidString.lowercased())
            if mode == "open" || mode == "open-device" {
                let value = try await repo.read(record)
                emit("READ|" + String(data: value?.payload ?? Data(), encoding: .utf8)!)
            } else if mode == "hold" {
                _ = try await repo.apply(mutation(repo.identity))
                emit("OWNER_HELD")
                try await Task.sleep(for: .seconds(25))
            } else if mode.hasPrefix("barrier-") {
                let isRead = mode.hasSuffix("Read")
                if isRead { _ = try await repo.apply(mutation(repo.identity)) }
                let operation = Task {
                    if isRead { _ = try await repo.read(record) }
                    else { _ = try await repo.apply(mutation(repo.identity)) }
                }
                try await pause.waitForEntry()
                do { try await repo.recordResetIntent(operationID: uuid(77)); throw ProbeError.unexpected }
                catch FencedGuestRepositoryError.busy { emit("RESET_BUSY_DURING_INFLIGHT") }
                await pause.release(); try await operation.value
                try await repo.recordResetIntent(operationID: uuid(77)); emit("RESET_COMMITTED")
                do { _ = try await repo.read(record); throw ProbeError.unexpected }
                catch FencedGuestRepositoryError.fenced { emit("READ_FENCED") }
                do { _ = try await repo.apply(mutation(repo.identity, n: 12)); throw ProbeError.unexpected }
                catch FencedGuestRepositoryError.fenced { emit("APPLY_FENCED") }
            } else if mode.hasPrefix("crash-") {
                _ = try await repo.apply(mutation(repo.identity))
                try await repo.recordResetIntent(operationID: uuid(77))
                throw ProbeError.unexpected
            } else if mode == "create" {
                _ = try await repo.apply(mutation(repo.identity)); emit("SEEDED")
            } else if mode == "reset" || mode == "reject-pending" {
                try await repo.recordResetIntent(operationID: uuid(77)); emit("RESET_COMMITTED")
            } else if mode.hasPrefix("inject-") {
                let failure: GuestRepositoryFailure
                switch mode {
                case "inject-afterRecord": failure = .afterRecord
                case "inject-afterReceipt": failure = .afterReceipt
                case "inject-beforeSave": failure = .beforeSave
                case "inject-afterSave": failure = .afterSave
                default: throw ProbeError.unexpected
                }
                do { _ = try await repo.apply(mutation(repo.identity), injecting: failure); throw ProbeError.unexpected }
                catch let error as GuestRepositoryError { emit("INJECTED|" + String(describing: error)) }
                if mode != "inject-afterSave" {
                    guard try await repo.read(record) == nil else { throw ProbeError.unexpected }
                    emit("PRE_SAVE_ROLLED_BACK")
                } else {
                    do { _ = try await repo.read(record); throw ProbeError.unexpected }
                    catch GuestRepositoryError.unavailable { emit("INDETERMINATE_ACTOR_INVALIDATED") }
                }
            } else if mode == "reconcile" {
                let result = try await repo.apply(mutation(repo.identity))
                emit("REPLAY|" + String(describing: result.status))
                guard let value = try await repo.read(record), value.payload == Data("synthetic-v3-11".utf8) else { throw ProbeError.unexpected }
            } else if mode == "invalid-reset" {
                do { try await repo.recordResetIntent(operationID: UUID(uuidString: "00000000-0000-0000-0000-000000000000")!); throw ProbeError.unexpected }
                catch FencedGuestRepositoryError.invalidState { emit("INVALID_RESET_REFUSED") }
                _ = try await repo.apply(mutation(repo.identity)); emit("AFTER_INVALID_APPLIED")
            } else { fatalError("unknown mode") }
        } catch { emit("ERROR|\(error)") }
    }
}
