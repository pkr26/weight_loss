import Darwin
import DomainTypes
import Foundation
@testable import ProtectedLocalStore
private func emit(_ s: String) { FileHandle.standardOutput.write(Data((s + "\n").utf8)) }
private func uuid(_ n: Int) -> UUID { UUID(uuidString: String(format: "00000000-0000-4000-8000-%012llx", UInt64(n)))! }
private let record = RecordID(rawValue: uuid(3))!
private enum ProbeError: Error { case blocked }
private func mutation(_ identity: GuestWorkspaceIdentity) -> GuestLocalMutation {
 GuestLocalMutation(metadata: LocalCommandMetadata(workspaceID:identity.workspaceID,commandID:CommandID(rawValue:uuid(11))!,
 deviceID:identity.deviceID,occurredAt:Instant(millisecondsSince1970:1_723_456_789_011)!,deliveryScope:.localOnly),
 recordID:record,payload:Data("synthetic-status-store".utf8))
}
@main struct StatusWorker {
 static func main() async throws {
  let a=CommandLine.arguments;guard a.count==4 else { fatalError("mode locator workspace") }
  let mode=a[1],root=URL(fileURLWithPath:a[2],isDirectory:true),workspace=URL(fileURLWithPath:a[3],isDirectory:true)
  let device=DeviceID(rawValue:uuid(mode.contains("foreign-device") ? 9:2))!
  let statusHook: @Sendable (V3ResetStatusBoundary) -> Void = { point in
   if mode == "crash-status-"+String(describing:point) {
    emit("STATUS_LOCK|"+String(describing:point));_=kill(getpid(),SIGKILL);fatalError("kill failed")
   }
   if mode == "hold-status-"+String(describing:point) {
    emit("STATUS_LOCK|"+String(describing:point));Thread.sleep(forTimeInterval:20)
   }
  }
  let intentHook: @Sendable (FencedGuestIntentBoundary) -> Void = { point in
   if mode == "crash-reset-"+String(describing:point) {
    emit("RESET_BOUNDARY|"+String(describing:point));_=kill(getpid(),SIGKILL);fatalError("kill failed")
   }
  }
  let check: @Sendable (URL) throws -> Void = { item in
   if mode == "reject-active" && item.lastPathComponent == "reset.active" { throw ProbeError.blocked }
   if mode == "reject-repository" && item.lastPathComponent == "repository.version" { throw ProbeError.blocked }
  }
  let life=try V3WorkspaceLifecycle(syntheticRoot:root,syntheticWorkspaceRoot:workspace,deviceID:device,
      protectionCheck:check,intentBoundary:intentHook,statusBoundary:statusHook)
  do {
   if mode == "create" || mode == "hold-owner" || mode == "drop-owner" {
    var repo: FencedGuestRepositoryV3?=try life.createFreshWorkspace()
    let identity=repo!.identity
    _=try await repo!.apply(mutation(identity))
    emit("CREATED|"+identity.workspaceID.rawValue.uuidString.lowercased())
    if mode == "drop-owner" { repo=nil;emit("ACTOR_RELEASED_LEASE_HELD");try await Task.sleep(for:.seconds(20)) }
    if mode == "hold-owner" { emit("OWNER_HELD");try await Task.sleep(for:.seconds(20)) }
   } else if mode == "reset" || mode.hasPrefix("crash-reset-") {
    let repo=try life.openExistingWorkspace()
    try await repo.recordResetIntent(operationID:uuid(77));emit("RESET_COMMITTED")
   } else if mode == "open" {
    let repo=try life.openExistingWorkspace();let value=try await repo.read(record)
    emit("OPEN|"+String(data:value?.payload ?? Data(),encoding:.utf8)!)
   } else if mode == "status" || mode == "status-foreign-device" || mode == "reject-active" || mode == "reject-repository" || mode.hasPrefix("crash-status-") || mode.hasPrefix("hold-status-") {
    emit("STATUS|"+String(describing:try life.inspectResetIntent()))
   } else { fatalError("unknown mode") }
  } catch { emit("ERROR|"+String(describing:error)) }
 }
}
