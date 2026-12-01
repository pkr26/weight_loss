import Darwin
import DomainTypes
import Foundation
import ProtectedLocalStore

@main
struct AtomicSimulatorWorker {
    static func uuid(_ number: Int) -> UUID {
        UUID(uuidString: String(format: "00000000-0000-4000-8000-%012llx", UInt64(number)))!
    }
    static let workspace = WorkspaceID(rawValue: uuid(1))!
    static let record = RecordID(rawValue: uuid(3))!

    static func command(_ number: Int, value: Int64, scope: LocalDeliveryScope) -> SyntheticMutation {
        let metadata = LocalCommandMetadata(workspaceID: workspace,
                                            commandID: CommandID(rawValue: uuid(number))!,
                                            deviceID: DeviceID(rawValue: uuid(2))!,
                                            occurredAt: Instant(millisecondsSince1970: 1_700_000_000_000)!,
                                            deliveryScope: scope)
        return SyntheticMutation(metadata: metadata, recordID: record, value: value)
    }

    static func matches(_ store: SyntheticAtomicCommandStore, value: Int64?, receipts: Int, outbox: Int) async throws -> Bool {
        let snapshot = try await store.snapshot(workspaceID: workspace, recordID: record)
        return snapshot.value == value && snapshot.receiptCount == receipts && snapshot.outboxCount == outbox
    }

    static func main() async {
        guard CommandLine.arguments.count == 3 else { exit(64) }
        let mode = CommandLine.arguments[1]
        let directory = URL(fileURLWithPath: CommandLine.arguments[2], isDirectory: true)
        do {
            switch mode {
            case "save-then-crash":
                let store = try SyntheticAtomicCommandStore(syntheticDirectory: directory)
                do {
                    _ = try await store.commit(command(100, value: 11, scope: .localOnly), injecting: .afterSave)
                    print("EXPECTED_INDETERMINATE_MISSING")
                    exit(1)
                } catch SyntheticTransactionError.indeterminate {}
                guard try await matches(store, value: 11, receipts: 1, outbox: 0) else { exit(1) }
                try FileHandle.standardOutput.write(contentsOf: Data("SYNTHETIC_ATOMIC_LOCK_HELD\n".utf8))
                try await Task.sleep(for: .seconds(12))
                withExtendedLifetime(store) {}
                kill(getpid(), SIGKILL)
            case "expect-busy":
                do {
                    _ = try SyntheticAtomicCommandStore(syntheticDirectory: directory)
                    print("UNEXPECTED_OPEN")
                    exit(1)
                } catch SyntheticTransactionError.busy { print("EXPECTED_BUSY") }
            case "recover-and-apply":
                let store = try SyntheticAtomicCommandStore(syntheticDirectory: directory)
                guard try await matches(store, value: 11, receipts: 1, outbox: 0) else { exit(1) }
                guard try await store.commit(command(100, value: 11, scope: .localOnly)) == .replayed else { exit(1) }
                do {
                    _ = try await store.commit(command(100, value: 11, scope: .appSync))
                    print("EXPECTED_CONFLICT_MISSING")
                    exit(1)
                } catch SyntheticTransactionError.conflictingCommand {}
                guard try await store.commit(command(101, value: 22, scope: .appSync)) == .applied else { exit(1) }
                guard try await matches(store, value: 22, receipts: 2, outbox: 1) else { exit(1) }
                print("CRASH_REPLAY_AND_SYNTHETIC_OUTBOX_PASSED")
            case "real-readonly-save-failure":
                let store = try SyntheticAtomicCommandStore(syntheticDirectory: directory, allowsSave: false)
                do {
                    _ = try await store.commit(command(102, value: 33, scope: .appSync))
                    print("EXPECTED_SAVE_FAILURE_MISSING")
                    exit(1)
                } catch SyntheticTransactionError.indeterminate {}
                guard try await matches(store, value: 22, receipts: 2, outbox: 1) else { exit(1) }
                print("ACTUAL_SWIFTDATA_SAVE_FAILED_INDETERMINATE")
            case "verify-after-save-failure":
                let store = try SyntheticAtomicCommandStore(syntheticDirectory: directory)
                guard try await matches(store, value: 22, receipts: 2, outbox: 1) else { exit(1) }
                guard try await store.commit(command(101, value: 22, scope: .appSync)) == .replayed else { exit(1) }
                print("PRIOR_ATOMIC_STATE_PRESERVED")
            default:
                exit(64)
            }
        } catch {
            print("SYNTHETIC_ATOMIC_WORKER_FAILED")
            exit(1)
        }
    }
}
