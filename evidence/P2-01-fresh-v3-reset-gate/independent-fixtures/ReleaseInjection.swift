import Foundation
import ProtectedLocalStore
func api(repository: FencedGuestRepositoryV3, mutation: GuestLocalMutation) async throws {
 _ = try await repository.apply(mutation, injecting: .afterSave)
 try await repository.recordResetIntent(operationID: UUID(), injecting: .afterRename)
}
