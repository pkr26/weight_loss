import Darwin
import Foundation
import ProtectedLocalStore

func emit(_ text: String) { FileHandle.standardOutput.write(Data((text + "\n").utf8)) }

@main struct RecoveryStagingWorker {
    static func main() throws {
        let args = CommandLine.arguments
        guard args.count >= 3 else { fatalError("mode and synthetic root required") }
        let mode = args[1]
        let root = URL(fileURLWithPath: args[2], isDirectory: true)
        let instance = try ProtectedRecoveryStaging(syntheticRoot: root, protectionCheck: { _ in })
        switch mode {
        case "create-root":
            try instance.createFreshRoot()
            emit("ROOT_CREATED")
        case "create-stage":
            emit("STAGE_CREATED|" + (try instance.createSyntheticStage()).uuidString.lowercased())
        case "hold-and-crash":
            let id = try instance.createSyntheticStage()
            emit("STAGE_HELD|" + id.uuidString.lowercased())
            Thread.sleep(forTimeInterval: 15)
            _ = kill(getpid(), SIGKILL)
            fatalError("SIGKILL failed")
        case "create-partial":
            do { _ = try instance.createSyntheticStage(injecting: .afterMarker); fatalError("missing failure") }
            catch RecoveryStagingError.unavailable { emit("PARTIAL_CREATED") }
        case "cleanup", "expect-busy", "expect-invalid", "cleanup-partial-first", "cleanup-partial-payload":
            guard args.count == 4, let id = UUID(uuidString: args[3]) else { fatalError("stage ID required") }
            switch mode {
            case "cleanup":
                try instance.cleanupSyntheticStage(id: id)
                emit("CLEANED")
            case "expect-busy":
                do { try instance.cleanupSyntheticStage(id: id); fatalError("live stage cleaned") }
                catch RecoveryStagingError.busy { emit("EXPECTED_BUSY") }
            case "expect-invalid":
                do { try instance.cleanupSyntheticStage(id: id); fatalError("partial stage cleaned") }
                catch RecoveryStagingError.invalidState { emit("EXPECTED_INVALID") }
                catch RecoveryStagingError.unavailable { emit("EXPECTED_UNAVAILABLE") }
            case "cleanup-partial-first":
                do { try instance.cleanupSyntheticStage(id: id, injecting: .afterFirstUnlink); fatalError("missing cleanup failure") }
                catch RecoveryStagingError.unavailable { emit("PARTIAL_CLEANUP") }
            default:
                do { try instance.cleanupSyntheticStage(id: id, injecting: .afterPayloadUnlink); fatalError("missing cleanup failure") }
                catch RecoveryStagingError.unavailable { emit("PARTIAL_CLEANUP") }
            }
        default: fatalError("unknown mode")
        }
    }
}
