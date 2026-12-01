import Darwin
import DomainTypes
import Foundation
@testable import ProtectedLocalStore

private func emit(_ text: String) { FileHandle.standardOutput.write(Data((text + "\n").utf8)) }
private let workspace = WorkspaceID(rawValue: UUID(uuidString: "00000000-0000-4000-8000-000000000001")!)!
private let device = DeviceID(rawValue: UUID(uuidString: "00000000-0000-4000-8000-000000000002")!)!
private let identity = GuestWorkspaceIdentity(workspaceID: workspace, deviceID: device)
private enum TestFailure: Error { case injected, badProtection }

@main struct AdmissionWorker {
    static func main() throws {
        let a = CommandLine.arguments
        guard a.count == 6, let stages = Int(a[4]), let bytes = UInt64(a[5]) else { fatalError("mode root source count bytes") }
        let mode = a[1], root = URL(fileURLWithPath: a[2], isDirectory: true), source = URL(fileURLWithPath: a[3], isDirectory: true)
        let protection: @Sendable (URL) throws -> Void = { url in
            if mode == "reject-destination", url.lastPathComponent == "snapshot.sqlite" { throw TestFailure.injected }
            if mode == "reject-completion", url.lastPathComponent == "complete.version" { throw TestFailure.injected }
        }
        let callback: @Sendable (URL, URL) throws -> Void = { sourceFile, destination in
            let attrs = try FileManager.default.attributesOfItem(atPath: destination.path)
            let fresh = URL(fileURLWithPath: destination.path)
            guard (attrs[.size] as? NSNumber)?.uint64Value == 0,
                  (attrs[.posixPermissions] as? NSNumber)?.intValue == 0o600,
                  try fresh.resourceValues(forKeys: [.isExcludedFromBackupKey]).isExcludedFromBackup == true else {
                throw TestFailure.badProtection
            }
            if sourceFile.lastPathComponent == "GuestRepository.sqlite" {
                switch mode {
                case "grow-source":
                    let out = try FileHandle(forWritingTo: sourceFile); defer { try? out.close() }
                    try out.seekToEnd(); try out.write(contentsOf: Data(repeating: 0x61, count: 131072)); try out.synchronize()
                case "replace-source":
                    let replacement = sourceFile.deletingLastPathComponent().appendingPathComponent("test-replacement")
                    try Data("synthetic-replacement".utf8).write(to: replacement)
                    guard rename(replacement.path, sourceFile.path) == 0 else { throw TestFailure.injected }
                case "replace-shm":
                    let shm = sourceFile.deletingLastPathComponent().appendingPathComponent("GuestRepository.sqlite-shm")
                    let new = sourceFile.deletingLastPathComponent().appendingPathComponent("synthetic-shm-replacement")
                    try Data("replacement synthetic shm".utf8).write(to: new)
                    guard rename(new.path, shm.path) == 0 else { throw TestFailure.injected }
                case "remove-wal":
                    let wal = sourceFile.deletingLastPathComponent().appendingPathComponent("GuestRepository.sqlite-wal")
                    if FileManager.default.fileExists(atPath: wal.path) { try FileManager.default.removeItem(at: wal) }
                case "copy-crash":
                    emit("COPY_LOCKS_HELD_EMPTY_PROTECTED_DESTINATION")
                    _ = kill(getpid(), SIGKILL)
                    fatalError("SIGKILL failed")
                case "copy-held":
                    emit("COPY_LOCKS_HELD_EMPTY_PROTECTED_DESTINATION")
                    Thread.sleep(forTimeInterval: 20)
                default: break
                }
            }
        }
        let selectedIdentity = mode.contains("wrong-identity") ? GuestWorkspaceIdentity(workspaceID: workspace, deviceID: DeviceID(rawValue: UUID(uuidString: "00000000-0000-4000-8000-000000000009")!)!) : identity
        let admission = try RecoveryAdmission(syntheticRoot: root, syntheticSource: source, identity: selectedIdentity,
            purpose: .repositoryRecoveryCandidate, limits: .init(stages: stages, copiedBytes: bytes),
            protectionCheck: protection, beforeCopy: callback)
        if mode == "create-root" || mode == "create-root-wrong-identity" { try admission.createFreshRoot(); emit("ROOT_CREATED"); return }
        if mode.hasPrefix("inject-") {
            let stage: RecoveryAdmissionFailure
            switch mode {
            case "inject-directory": stage = .afterDirectory
            case "inject-marker": stage = .afterMarker
            case "inject-copy": stage = .afterFirstCopy
            case "inject-completion": stage = .beforeCompletion
            default: fatalError("unknown injection")
            }
            do { _ = try admission.admit(injecting: stage); emit("UNEXPECTED_SUCCESS"); exit(2) }
            catch { emit("INJECTED_REFUSAL|\(error)"); return }
        }
        do {
            let result = try admission.admit()
            emit("ADMITTED|\(result.id.uuidString.lowercased())|\(result.copiedBytes)")
            if mode == "admit-hold" { Thread.sleep(forTimeInterval: 20) }
        } catch { emit("REFUSED|\(error)") }
    }
}
