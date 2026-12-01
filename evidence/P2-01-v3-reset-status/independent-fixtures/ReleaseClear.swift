import ProtectedLocalStore
func erase(lifecycle:V3WorkspaceLifecycle) throws { try lifecycle.clearResetIntent() }
