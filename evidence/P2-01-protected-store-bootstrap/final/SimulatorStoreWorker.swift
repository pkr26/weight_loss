import Darwin
import Foundation
import ProtectedLocalStore

@main
struct SimulatorStoreWorker {
    static func main() async {
        guard CommandLine.arguments.count == 3 else { exit(64) }
        let mode = CommandLine.arguments[1]
        let directory = URL(fileURLWithPath: CommandLine.arguments[2], isDirectory: true)
        do {
            switch mode {
            case "hold-then-crash":
                let store = try ProtectedFixtureStore(syntheticDirectory: directory, protectionCheck: { _ in })
                try await store.writeSyntheticFixture(sequence: 313)
                try FileHandle.standardOutput.write(contentsOf: Data("SYNTHETIC_LOCK_HELD\n".utf8))
                try await Task.sleep(for: .seconds(12))
                withExtendedLifetime(store) {}
                kill(getpid(), SIGKILL)
            case "expect-busy":
                do {
                    _ = try ProtectedFixtureStore(syntheticDirectory: directory, protectionCheck: { _ in })
                    print("UNEXPECTED_OPEN")
                    exit(1)
                } catch ProtectedFixtureStoreError.busy {
                    print("EXPECTED_BUSY")
                }
            case "read-after-crash":
                let store = try ProtectedFixtureStore(syntheticDirectory: directory, protectionCheck: { _ in })
                let values = try await store.readSyntheticFixtureSequences()
                guard values == [313] else { print("UNEXPECTED_SYNTHETIC_VALUES"); exit(1) }
                print("SYNTHETIC_RECORD_RECOVERED")
            default:
                exit(64)
            }
        } catch {
            print("SYNTHETIC_WORKER_FAILED")
            exit(1)
        }
    }
}
