# P1-02 local command metadata: independent source review

**Result: GREEN for the bounded source revision below.** This is a source
review only; the separate tester must run independent tests.

The immutable `LocalCommandMetadata` contains distinct nominal WorkspaceID,
CommandID and DeviceID values, an `Instant` and an explicit delivery scope.
It requires no AccountGeneration and does not form a server wire envelope. A
workspace identifier is documented as a local partition, never authorization.
The type imports Foundation only and uses Swift's checked Sendable conformance.

The six scope cases match the local outbox contract in data-and-sync §2.
`localOnly` is marked prohibited for cloud delivery; every other scope returns
`requiresAdditionalChecks`, rather than granting account, consent or network
authorization. This is classification only, not an enforced transport guard.
The tests enumerate all six scopes and retain separate guest identities.

No persistence, atomic outbox, transport, consent, account-generation
validation, synchronization or product requirement is established by this
component. Those remain separate implementation and security tests.

| Reviewed file | SHA-256 |
| --- | --- |
| `frontend/Packages/ProductCore/Sources/DomainTypes/LocalCommandMetadata.swift` | `04be0f646760fb91252dbe0db402122cab0bbbe349db8b2cf9c8481cb297f234` |
| `frontend/Packages/ProductCore/Tests/DomainTypesTests/LocalCommandMetadataTests.swift` | `7009b5bb9799a93c9e8bfd9c75ea648aa59c33c939dff4c83ac8476fa27fc1c1` |
