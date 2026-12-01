import Darwin
import DomainTypes
import Foundation
@testable import ProtectedLocalStore
private func emit(_ s: String) { FileHandle.standardOutput.write(Data((s + "\n").utf8)) }
private func uuid(_ n: Int) -> UUID { UUID(uuidString: String(format: "00000000-0000-4000-8000-%012llx", UInt64(n)))! }
private let record = RecordID(rawValue: uuid(3))!
private enum ProbeError: Error { case unexpected }
private func mutation(_ identity: GuestWorkspaceIdentity) -> GuestLocalMutation {
 GuestLocalMutation(metadata: LocalCommandMetadata(workspaceID: identity.workspaceID, commandID: CommandID(rawValue: uuid(11))!,
 deviceID: identity.deviceID, occurredAt: Instant(millisecondsSince1970: 1_723_456_789_011)!, deliveryScope: .localOnly),
 recordID: record, payload: Data("synthetic-lifecycle".utf8))
}
@main struct LifecycleWorker {
 static func main() async throws {
  let a=CommandLine.arguments; guard a.count == 4 else { fatalError("mode locator workspace") }
  let mode=a[1], root=URL(fileURLWithPath:a[2],isDirectory:true), workspace=URL(fileURLWithPath:a[3],isDirectory:true)
  let device = DeviceID(rawValue: uuid(mode.contains("foreign-device") ? 9 : 2))!
  let barrier: @Sendable (V3WorkspaceLifecycleBoundary) -> Void = { point in
   if mode == "crash-"+String(describing:point) {
    emit("LIFECYCLE_BOUNDARY|"+String(describing:point)); _=kill(getpid(),SIGKILL); fatalError("SIGKILL failed")
   }
   if mode == "hold-"+String(describing:point) {
    emit("LIFECYCLE_BOUNDARY_HELD|"+String(describing:point)); Thread.sleep(forTimeInterval:20)
   }
  }
  let verifier: @Sendable (URL) throws -> Void = { item in
   if item.lastPathComponent == "locator.pending" {
    let attrs=try FileManager.default.attributesOfItem(atPath:item.path)
    if (attrs[.size] as? NSNumber)?.uint64Value == 0 {
     var fresh=URL(fileURLWithPath:item.path);fresh.removeCachedResourceValue(forKey:.isExcludedFromBackupKey)
     guard (attrs[.posixPermissions] as? NSNumber)?.intValue == 0o600,
           try fresh.resourceValues(forKeys:[.isExcludedFromBackupKey]).isExcludedFromBackup == true else { throw ProbeError.unexpected }
     emit("EMPTY_EXCLUDED_LOCATOR")
     if mode == "reject-pending" { throw ProbeError.unexpected }
    }
   }
  }
  let life=try V3WorkspaceLifecycle(syntheticRoot:root,syntheticWorkspaceRoot:workspace,deviceID:device,protectionCheck:verifier,boundary:barrier)
  do {
   if mode == "create" || mode == "reject-pending" || mode.hasPrefix("crash-") || mode.hasPrefix("hold-") {
    let repo=try life.createFreshWorkspace()
    emit("IDENTITY|"+repo.identity.workspaceID.rawValue.uuidString.lowercased())
    _=try await repo.apply(mutation(repo.identity));emit("SEEDED")
    if mode == "hold-owner" { emit("OWNER_HELD"); try await Task.sleep(for:.seconds(20)) }
   } else if mode == "open" || mode == "open-foreign-device" {
    let repo=try life.openExistingWorkspace()
    emit("IDENTITY|"+repo.identity.workspaceID.rawValue.uuidString.lowercased())
    let value=try await repo.read(record)
    emit("READ|"+String(data:value?.payload ?? Data(),encoding:.utf8)!)
   } else if mode == "reset" {
    let repo=try life.openExistingWorkspace()
    emit("IDENTITY|"+repo.identity.workspaceID.rawValue.uuidString.lowercased())
    try await repo.recordResetIntent(operationID:uuid(77));emit("RESET_COMMITTED")
   } else { fatalError("unknown mode") }
  } catch { emit("ERROR|"+String(describing:error)) }
 }
}
