import Foundation
import ProtectedLocalStore

func productionAPI() throws {
    let store = try GuestWorkspaceIdentityStore()
    _ = try store.createFresh()
    _ = try store.loadExisting()
}

func debugSeamMustNotExist(_ directory: URL) throws {
    let store = try GuestWorkspaceIdentityStore(syntheticDirectory: directory, protectionCheck: { _ in })
    _ = try store.createFresh(injecting: .afterRename)
}
