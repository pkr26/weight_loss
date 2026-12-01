import DomainTypes
import Foundation
import ProtectedLocalStore
func api(device: DeviceID, directory: URL) throws {
 _ = try FencedGuestRepositoryV3(syntheticRoot: directory, mode: .createFreshWorkspace(deviceID: device), protectionCheck: { _ in }, barrier: { _ in }, intentBoundary: { _ in })
}
