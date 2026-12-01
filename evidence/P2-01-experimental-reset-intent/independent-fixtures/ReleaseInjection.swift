import Foundation
import ProtectedLocalStore
func api(journal: ExperimentalResetIntentJournal, operation: UUID) throws {
 _ = try journal.recordIntent(operationID: operation, injecting: .afterRename)
}
