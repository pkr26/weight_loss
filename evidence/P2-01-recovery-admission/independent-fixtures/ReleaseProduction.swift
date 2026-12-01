import DomainTypes
import ProtectedLocalStore
func production(identity: GuestWorkspaceIdentity) throws {
    let value = try RecoveryAdmission(identity: identity, purpose: .repositoryRecoveryCandidate, limits: .init(stages: 2, copiedBytes: 10_000_000))
    try value.createFreshRoot()
    _ = try value.admit()
}
