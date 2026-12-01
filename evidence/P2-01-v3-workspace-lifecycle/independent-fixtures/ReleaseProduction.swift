import Foundation
import ProtectedLocalStore
func api() async throws {
 let lifecycle = try V3WorkspaceLifecycle()
 let repository = try lifecycle.openExistingWorkspace()
 try await repository.recordResetIntent(operationID: UUID())
}
