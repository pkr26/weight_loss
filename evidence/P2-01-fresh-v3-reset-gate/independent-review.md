# Independent security review: fresh V3 reset-intent gate

**Verdict: GREEN for the fresh-only, unintegrated V3 repository gate.** Separate independent tests on this frozen revision remain required. This is not V2 migration, global reset/erasure enforcement or production health-data readiness.

## Reviewed revision and SHA-256

- `frontend/Packages/ProductData/Sources/ProtectedLocalStore/FencedGuestRepositoryV3.swift`: `58e3866a7e13f9ac98662472b3de705ef043f85670054df169bf4b101e3eabb7`
- `frontend/Packages/ProductData/Sources/ProtectedLocalStore/GuestLocalRepository.swift`: `85fb462eed4daf6da070a95a8a313ce098f3057b0819097fae9e170ab99a42f8`
- `frontend/Packages/ProductData/Tests/ProtectedLocalStoreTests/FencedGuestRepositoryV3Tests.swift`: `56fbeccfa9d16729c15616aa81b7f0e9f28d7027496a39fc367ed3b2e2d69209`
- `frontend/Packages/ProductData/FencedGuestRepositoryV3.md`: `307a6b594185ba81a8c3317c526efbc2cadf29523c5299028f49cdae1650b5cf`
- `frontend/Packages/ProductData/Package.swift`: `af05d50ccc8b2737076b9721357b8d4e476b22b3c8839d6ed3b5b852163d4446`

## Findings

- V3 uses an explicit new workspace namespace and a newly generated WorkspaceID, while production checks the supplied DeviceID against the existing installation identity. It does not migrate, delete, read or fence V1/V2 or legacy staging. Reopening requires the exact V3 WorkspaceID and DeviceID; a durable V3 locator is not implemented. Missing locator or lifecycle evidence must not trigger implicit creation or replacement.
- The wrapper privately owns its repository engine and retains its owner lock for process lifetime. Existing opens verify the V3 identity and reset marker before opening SwiftData or creating preflight copies. The engine is not exposed by a public V3 API. The package-internal controlled-directory initializer is a trusted implementation boundary, not protection from malicious same-module/same-sandbox code.
- Each read/apply sets an actor-isolated in-flight flag before awaiting the underlying actor and retains it through the post-check. Competing wrapper operations, including reset-intent publication, return busy until that operation exits. This addresses the actor-reentrancy race identified during review: a reset cannot be confirmed while an earlier wrapper save remains in flight. The owner publishes the intent under its already-held lease; another process cannot acquire that lease while the owner lives.
- Intent uses a UUIDv4 operation ID and protected/excluded exclusive pending file, flushes the file and directory, then performs exclusive rename and directory sync. The actor blocks itself before starting the write. A pending, corrupt or unknown marker fails closed on reopen, and a confirmed active intent blocks later V3 reads/writes. Failures after pending creation are indeterminate. An unconfirmed attempt that leaves no durable marker after power loss cannot be inferred; no actual power-loss guarantee is claimed.
- V3 does not enforce reset on V2, old readers, preflight/recovery copies, imports, sync, other devices, widgets, notifications or backups. It does not authorize a reset, erase data, rotate a server-issued generation or implement a clearing/completion action. Restoring an old ready marker or losing the namespace can roll back the gate; durable lifecycle, anti-resurrection, cleanup and erasure policy remain open. Protected copies and identifiers remain sensitive.
- The reviewer compared the underlying engine against the previously reviewed repository: the new change adds only a package-internal controlled-directory initializer; the earlier package-internal schema/helper visibility and semantic validator were reviewed with recovery admission. The implementer reports 74/74 full host tests, 7/7 targeted iOS simulator tests, successful host/iOS Release builds and absence of DEBUG seams. Independent process/actor-reentrancy, failure-boundary and Release checks are still required.

Physical iPhone file protection/backup, real power-loss behavior, V2 migration, durable workspace locator, all-consumer suppression, real-data retention/deletion and application integration remain open. No real health data is approved by this review.
