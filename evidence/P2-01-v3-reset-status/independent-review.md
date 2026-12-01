# Independent security review: V3 reset-intent status observation

**Verdict: GREEN for the bounded read-only marker observer.** Separate independent testing on this frozen revision remains required. This is not permission to clean up or proof of erasure, data health, recoverability or anti-rollback.

## Reviewed revision and SHA-256

- `frontend/Packages/ProductData/Sources/ProtectedLocalStore/V3WorkspaceLifecycle.swift`: `cfa04097ae152a820661db15d53954a9662fb7167b704cef52142d1aca4ac1fc`
- `frontend/Packages/ProductData/Sources/ProtectedLocalStore/FencedGuestRepositoryV3.swift`: `697dc2d13f2a25206e1ae18a3566feb82d227c7044895468a10f49348f7fa231`
- `frontend/Packages/ProductData/Tests/ProtectedLocalStoreTests/V3ResetStatusTests.swift`: `e60cbada44e76cd9828ce48cdd61a598d067509e475655d7603fbd5a1bbd336b`
- `frontend/Packages/ProductData/V3ResetIntentStatus.md`: `063e68099f5d544c9de13f62ef6f36df5d9d10d920a5b1db98646f04f5bd3afc`
- `frontend/Packages/ProductData/Sources/ProtectedLocalStore/GuestLocalRepository.swift` (unchanged): `85fb462eed4daf6da070a95a8a313ce098f3057b0819097fae9e170ab99a42f8`
- `frontend/Packages/ProductData/Package.swift` (unchanged): `af05d50ccc8b2737076b9721357b8d4e476b22b3c8839d6ed3b5b852163d4446`

## Findings

- The public observer rechecks installation identity and obtains the locator, V3 owner and private repository locks in that order. A live V3 owner holds its locks for process lifetime and makes observation busy. It uses the existing locator and V3 reset-marker parsers, verifies known layout, file types, workspace/device binding, protection and backup-exclusion metadata, then rechecks marker state. Both pending and active together and unknown/corrupt state fail closed.
- The method reads marker and filesystem metadata only. It does not open SQLite, SwiftData or Core Data, read health payloads, create preflight copies, clear a marker, or delete files. Retained preflight contents are not inspected. Status values mean only no local intent marker observed, a recorded opaque operation ID, or a pending marker needing review; an operation ID is sensitive local metadata.
- This is a snapshot, not a capability: a cooperating owner can change state after locks are released. `noIntentMarkerObserved` cannot establish that no prior reset/erasure occurred if evidence was lost or older files restored. A recorded marker does not prove data was deleted or a recovery copy is redundant. Any future cleanup must reacquire and hold appropriate locks, revalidate current state and have separate authoritative continuity/erasure policy.
- The reviewer compared both modified sources against the previously independently tested locator/gate revision. The new shared reset parser preserves refusal on a pending or active marker; the formerly uncertain case with both present now fails as invalid state. No path returns it as ready. The observer does not gate V2, backups, sync or other consumers and cannot prove semantic SQLite integrity.
- The implementer reports 84/84 full ProductData host tests, 5/5 focused iOS simulator tests and an iOS Release build with DEBUG hooks absent. The reviewer inspected source, diffs, hashes and log summaries; separate tester coverage of actual process contention/exit, unchanged files and Release seams is still required.

Physical-device lock/backup, power-loss durability, restore/anti-rollback authority, old/sole-copy preservation policy, actual deletion and all-consumer suppression remain open.
