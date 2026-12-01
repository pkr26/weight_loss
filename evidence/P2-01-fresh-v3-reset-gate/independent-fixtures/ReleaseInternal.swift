import DomainTypes
import Foundation
import ProtectedLocalStore
func bypass(identity: GuestWorkspaceIdentity, directory: URL) throws {
 _ = try GuestLocalRepository(controlledDirectory: directory, identity: identity, mode: .openExisting, protection: .platform)
}
