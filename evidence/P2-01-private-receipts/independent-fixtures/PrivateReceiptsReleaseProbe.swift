import DomainTypes
import Foundation
import ProtectedLocalStore

func productionAPI(identity: GuestWorkspaceIdentity, mutation: GuestLocalMutation, id: RecordID) async throws {
    let repository = try GuestLocalRepository(identity: identity, mode: .openExisting)
    let receipt = try await repository.apply(mutation)
    _ = receipt.workspaceID; _ = receipt.commandID; _ = receipt.recordID; _ = receipt.revision; _ = receipt.status
    _ = try await repository.read(id)
}

func historicalContentMustNotExist(_ receipt: GuestLocalMutationResult) {
    _ = receipt.record
    _ = receipt.payload
    _ = receipt.updatedAt
}
