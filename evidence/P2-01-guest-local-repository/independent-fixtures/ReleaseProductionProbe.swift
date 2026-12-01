import DomainTypes
import Foundation
import ProtectedLocalStore

func productionAPI(identity: GuestWorkspaceIdentity, mutation: GuestLocalMutation, id: RecordID) async throws {
    let repository = try GuestLocalRepository(identity: identity, mode: .openExisting)
    _ = try await repository.read(id)
    _ = try await repository.apply(mutation)
}
