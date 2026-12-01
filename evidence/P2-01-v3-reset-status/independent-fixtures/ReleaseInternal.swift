import Foundation
import ProtectedLocalStore
func bypass(root:URL,identity:GuestWorkspaceIdentity) throws {
 _ = try FencedGuestRepositoryV3.inspectLocalReset(root:root,identity:identity,protection:.platform,signal:{ _ in })
}
