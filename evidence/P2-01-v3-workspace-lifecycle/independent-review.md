# Independent security review: fresh V3 workspace lifecycle

**Verdict: GREEN for the fresh-only, unintegrated V3 locator.** Separate independent tests on this frozen revision remain required. It is not V1/V2 migration, an anti-rollback authority, global reset enforcement or approval for real health data.

## Reviewed revision and SHA-256

- `frontend/Packages/ProductData/Sources/ProtectedLocalStore/V3WorkspaceLifecycle.swift`: `a94f7cdda7c383b7db041a6d4698193fea4577fa74aadd584bd40fc9f543c633`
- `frontend/Packages/ProductData/Sources/ProtectedLocalStore/FencedGuestRepositoryV3.swift`: `239fc6b90d19487aa2fb64c6c36b9193d742a8fd6cac1049858fd974dfa64cb5`
- `frontend/Packages/ProductData/Sources/ProtectedLocalStore/GuestLocalRepository.swift` (unchanged): `85fb462eed4daf6da070a95a8a313ce098f3057b0819097fae9e170ab99a42f8`
- `frontend/Packages/ProductData/Tests/ProtectedLocalStoreTests/V3WorkspaceLifecycleTests.swift`: `12183cbab38d550ce67807decc5523a4ce1e058fe4ce7eabe8312c1ceb77f63e`
- `frontend/Packages/ProductData/V3WorkspaceLifecycle.md`: `47fdbe359518f46872bee14c2fe956e8a9fd89e945fe81a85e3864047cf4d83d`
- `frontend/Packages/ProductData/FencedGuestRepositoryV3.md`: `400da10b7d6dbcdbf63c717b51fa4dea0f77833f791be0bb2e010b8923fa5db9`
- `frontend/Packages/ProductData/Package.swift` (unchanged): `af05d50ccc8b2737076b9721357b8d4e476b22b3c8839d6ed3b5b852163d4446`

## Findings

- The public lifecycle requires an explicit fresh-workspace decision or existing-workspace open. It loads the existing installation DeviceID, creates a new WorkspaceID for an explicitly new V3 workspace, and never substitutes the unrelated workspace ID from the older identity store. Existing V1/V2 data, legacy staging and pre-locator V3 orphans are not adopted, migrated, deleted or automatically repaired.
- Under a protected locator lock, creation writes and synchronizes an exclusive installation/token-bound `creation.started` marker before creating V3. It writes the exact V3 workspace/device/token binding to an exclusive protected pending file, flushes, exclusively renames and synchronizes it before returning the actor. A failure after root creation is indeterminate and preserves partial artifacts. Open requires a complete, known protected marker set and passes its exact binding through the V3 owner, which checks the reset gate before opening SwiftData or making preflight copies.
- A missing, corrupt, mismatched, pending or unknown locator does not silently create a replacement. A V3 root without its locator is retained as an orphan. Both cannot distinguish total loss of all prior evidence from a genuine new workspace; restoring both locator and workspace to an earlier matching state can roll back the reset gate. The marker is not an authorization credential or an authenticated anti-rollback mechanism.
- Direct production initialization of `FencedGuestRepositoryV3` is now package-internal and public callers go through the lifecycle; this is a documented prelaunch Swift source compatibility change. DEBUG-only synthetic initializers remain test seams. This controls the public integration path, not malicious code with arbitrary same-module or same-sandbox access.
- The implementer reports 79/79 full ProductData host tests, 5/5 targeted iOS simulator tests, an iOS Release build and a public compile probe rejecting direct V3 initialization. The reviewer inspected source, documented boundaries, tests and hashes; independent tester evidence for separate-process races, kill/relaunch and Release seams remains required.

V3's local gate still does not fence V2/legacy readers, backups, recovery copies, sync or extensions; no erasure or completion is implemented. Backup exclusion is an OS hint. Physical-device protection/backup, actual power loss, restore/anti-rollback authority, lifecycle recovery, all-consumer suppression and real-data retention/deletion remain open.
