import DomainTypes
import Foundation
import ProtectedLocalStore
func api(device: DeviceID, workspace: WorkspaceID, mutation: GuestLocalMutation, record: RecordID) async throws {
 let repository = try FencedGuestRepositoryV3(mode: .openExistingWorkspace(workspaceID: workspace, deviceID: device))
 _ = try await repository.read(record)
 _ = try await repository.apply(mutation)
 try await repository.recordResetIntent(operationID: UUID())
}
