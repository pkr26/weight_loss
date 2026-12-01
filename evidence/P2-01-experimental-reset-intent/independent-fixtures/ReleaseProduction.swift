import Foundation
import ProtectedLocalStore
func api(identity: GuestWorkspaceIdentity, operation: UUID) throws {
 let journal = try ExperimentalResetIntentJournal(identity: identity)
 try journal.createFresh()
 _ = try journal.inspect()
 _ = try journal.recordIntent(operationID: operation)
}
