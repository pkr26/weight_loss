import Foundation
import DomainTypes
import ProtectedLocalStore
func bypass(root: URL, device: DeviceID) throws {
 _ = try V3WorkspaceLifecycle(syntheticRoot:root,syntheticWorkspaceRoot:root,deviceID:device,protectionCheck:{ _ in },statusBoundary:{ _ in })
}
