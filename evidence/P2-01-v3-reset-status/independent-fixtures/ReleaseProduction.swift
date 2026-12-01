import ProtectedLocalStore
func observe() throws -> V3ResetIntentStatus {
 let lifecycle = try V3WorkspaceLifecycle()
 return try lifecycle.inspectResetIntent()
}
