import ProtectedLocalStore
func bypass(lifecycle: V3WorkspaceLifecycle) throws { _ = try lifecycle.createFreshWorkspace(injecting: .afterRename) }
