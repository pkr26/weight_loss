import DomainTypes
import Foundation
import ProtectedLocalStore

func productionAPI(identity: GuestWorkspaceIdentity, mutation: GuestLocalMutation, id: RecordID) async throws {
    let repository = try GuestLocalRepository(identity: identity, mode: .openExisting)
    _ = try await repository.read(id)
    _ = try await repository.apply(mutation)
}

func debugSeamMustNotExist(directory: URL, identity: GuestWorkspaceIdentity, mutation: GuestLocalMutation) async throws {
    let repository = try GuestLocalRepository(syntheticDirectory: directory, identity: identity, mode: .createFresh, allowsSave: false, protectionCheck: { _ in })
    _ = try await repository.apply(mutation, injecting: .afterSave)
}
