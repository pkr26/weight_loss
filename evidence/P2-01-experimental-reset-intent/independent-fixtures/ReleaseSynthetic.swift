import Foundation
import ProtectedLocalStore
func api(identity: GuestWorkspaceIdentity, directory: URL) throws {
 _ = try ExperimentalResetIntentJournal(syntheticDirectory: directory, syntheticRepository: directory, identity: identity, protectionCheck: { _ in }, boundary: { _ in })
}
