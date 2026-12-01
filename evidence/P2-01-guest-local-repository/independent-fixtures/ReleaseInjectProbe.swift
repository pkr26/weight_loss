import ProtectedLocalStore
func injection(_ repo: GuestLocalRepository, _ mutation: GuestLocalMutation) async throws { _ = try await repo.apply(mutation, injecting: .afterSave) }
