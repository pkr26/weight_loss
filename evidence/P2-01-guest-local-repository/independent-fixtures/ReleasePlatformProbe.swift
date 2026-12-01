import Foundation
import ProtectedLocalStore
func noPlatformSeam(_ d: URL, _ i: GuestWorkspaceIdentity) throws { _ = try GuestLocalRepository(syntheticDirectoryWithPlatformVerifier: d, identity: i, mode: .createFresh) }
