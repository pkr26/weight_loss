import Darwin
import DomainTypes
import Foundation
import ProtectedLocalStore

func emit(_ text: String) { FileHandle.standardOutput.write(Data((text + "\n").utf8)) }
func describe(_ identity: GuestWorkspaceIdentity) -> String {
    "\(identity.workspaceID.rawValue.uuidString.lowercased())|\(identity.deviceID.rawValue.uuidString.lowercased())"
}

@main struct GuestIdentityWorker {
    static func main() throws {
        let arguments = CommandLine.arguments
        guard arguments.count == 3 else { fatalError("mode and synthetic directory required") }
        let mode = arguments[1]
        let directory = URL(fileURLWithPath: arguments[2], isDirectory: true)
        let gate = directory.deletingLastPathComponent().appendingPathComponent("gate-" + directory.lastPathComponent)
        let instance = try GuestWorkspaceIdentityStore(syntheticDirectory: directory, protectionCheck: { item in
            guard item.lastPathComponent == ".identity.pending", !FileManager.default.fileExists(atPath: gate.path) else { return }
            if mode == "hold-create" || mode == "crash-create" {
                try Data().write(to: gate)
                emit("PENDING_LOCK_HELD")
                if mode == "crash-create" {
                    Thread.sleep(forTimeInterval: 3)
                    _ = kill(getpid(), SIGKILL)
                    throw GuestIdentityError.unavailable
                }
                Thread.sleep(forTimeInterval: 20)
            }
        })
        switch mode {
        case "hold-create":
            emit("CREATED|" + describe(try instance.createFresh()))
        case "load":
            emit("LOADED|" + describe(try instance.loadExisting()))
        case "crash-create":
            _ = try instance.createFresh()
            fatalError("self termination failed")
        case "expect-busy":
            do { _ = try instance.loadExisting(); fatalError("concurrent load unexpectedly succeeded") }
            catch GuestIdentityError.busy { emit("EXPECTED_BUSY") }
        case "expect-invalid-create":
            do { _ = try instance.createFresh(); fatalError("existing destination was replaced") }
            catch GuestIdentityError.invalidState { emit("EXPECTED_INVALID_CREATE") }
        case "expect-invalid-load":
            do { _ = try instance.loadExisting(); fatalError("partial destination loaded") }
            catch GuestIdentityError.invalidState { emit("EXPECTED_INVALID_LOAD") }
        case "indeterminate":
            do { _ = try instance.createFresh(injecting: .afterDirectorySync); fatalError("missing injected failure") }
            catch GuestIdentityError.indeterminate { emit("EXPECTED_INDETERMINATE") }
        default: fatalError("unknown mode")
        }
    }
}
