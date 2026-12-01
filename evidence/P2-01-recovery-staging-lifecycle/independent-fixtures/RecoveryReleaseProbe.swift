import Foundation
import ProtectedLocalStore

func productionAPI() throws {
    let staging = try ProtectedRecoveryStaging()
    try staging.createFreshRoot()
    try staging.openExistingRoot()
}

func debugCleanupMustNotExist(_ root: URL, _ id: UUID) throws {
    let staging = try ProtectedRecoveryStaging(syntheticRoot: root, protectionCheck: { _ in })
    _ = try staging.createSyntheticStage()
    try staging.cleanupSyntheticStage(id: id)
}
