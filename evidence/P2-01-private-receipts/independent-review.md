# Independent security review: minimized V2 local receipts

**Verdict: GREEN for the unintegrated V2 receipt foundation.** Independent testing on these exact files remains required. Real-health integration, retention/erasure and physical-device readiness are not established.

## Reviewed files and SHA-256

- `frontend/Packages/ProductData/Sources/ProtectedLocalStore/GuestLocalRepository.swift`: `8b7e18f2eaba5fbf7774882254b417977282e6f06a369288c5f5c7a4a91f460d`
- `frontend/Packages/ProductData/Tests/ProtectedLocalStoreTests/GuestLocalRepositoryTests.swift`: `b190073a09a350079acd63901a24eb3b87c491b9db32b6b233a0225f9a00a435`
- `frontend/Packages/ProductData/GuestLocalRepository.md`: `d8f842ddcffb5f4c39abf4c4dddf43930725824457897f360736232bbbde021f`
- `frontend/Packages/ProductData/Package.swift`: `af05d50ccc8b2737076b9721357b8d4e476b22b3c8839d6ed3b5b852163d4446`

## Findings

- V2 receipts contain command, workspace and record IDs, revision, applied status, and a versioned validation digest. Historical payload and occurrence time are not receipt columns. A matching replay reports `alreadyApplied` with the original revision and opaque IDs, without returning either historical or current record content. Current content is read separately. Changed command content or metadata conflicts; record, receipt and workspace clock remain in one local-only transaction with no outbox, transport or fabricated account generation.
- The unkeyed command digest includes payload and occurrence time for replay validation. It is sensitive, not anonymization: guesses of low-entropy contents can be checked when other command fields are known. The documentation now states that plainly rather than asserting that historical contents cannot be reconstructed. A future erasure policy must address digests and all other retained copies.
- The reviewer identified a possible loss of latest-record semantic validation when removing historical content. The corrected source reconstructs the latest command from the current record, its receipt and bound identity, then checks the digest before read or replay. Clock, receipt sequence and workspace checks remain. This detects the examined inconsistency, not malicious self-consistent tampering or all corruption.
- V2 uses its own path, marker and SwiftData schema. Fresh V2 creation refuses an existing canonical V1 sibling; opening a V1 marker fails closed. No V1 migration or deletion is implemented. The implementer reports a process-separated genuine V1 preservation check; the independent tester should independently verify the exact files and sidecars. No missing store may be treated as proof that an old workspace never existed.
- The existing process-lifetime lock, protected/excluded storage, preflight checks and generic errors remain. Retained snapshots and full receipt history consume storage; no production retention, real-data recovery, reset or deletion policy is provided. SQLite pages, WAL files, snapshots, device backups and old V1 stores may retain previous values. This component does not establish secure physical deletion, actual backup contents, sidecar timing, framework log privacy or physical-device protection.
- The implementer reports 50/50 host and 54/54 simulator tests, real V1 preservation, separate-process replay and save-failure checks, and Release build success with DEBUG injection absent. The reviewer inspected the frozen source, documentation, hashes and implementation logs; independent tests are still required.

The no-pruning receipt invariant is specific to the current bounded foundation, not an indefinite retention policy. A reviewed privacy-preserving compaction/erasure and device-identity recovery design is required before health-data integration.
