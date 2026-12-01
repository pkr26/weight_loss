import DomainTypes
import ProtectedLocalStore
func bypass(workspace: WorkspaceID, device: DeviceID) throws {
 _ = try FencedGuestRepositoryV3(mode: .openExistingWorkspace(workspaceID: workspace, deviceID: device))
}
