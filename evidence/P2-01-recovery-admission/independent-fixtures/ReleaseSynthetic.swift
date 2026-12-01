import Foundation
import DomainTypes
import ProtectedLocalStore
func debugAPI(root: URL, source: URL, identity: GuestWorkspaceIdentity) throws {
    _ = try RecoveryAdmission(syntheticRoot: root, syntheticSource: source, identity: identity, purpose: .repositoryRecoveryCandidate, limits: .init(stages: 2, copiedBytes: 1), protectionCheck: { _ in })
}
