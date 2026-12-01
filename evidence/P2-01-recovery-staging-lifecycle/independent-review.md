# Independent security review: protected recovery staging scaffold

**Verdict: GREEN for the bounded staging scaffold and synthetic lifecycle.** The previously reopened review has been resolved by the platform observations below and the documentation update. The separate tester must still rerun and report the corrected tests. This is not an approved real-health recovery or deletion implementation.

## Reviewed files and SHA-256

- `frontend/Packages/ProductData/Sources/ProtectedLocalStore/ProtectedRecoveryStaging.swift`: `8c2df0b957073b695e3acb281d06de15027f7644221d60b765b4f4229a3b88d4`
- `frontend/Packages/ProductData/Tests/ProtectedLocalStoreTests/ProtectedRecoveryStagingTests.swift`: `f224aed11fe6f71286464a6990af4d1f68b8380d4e9bc531ec5d8df120f47e3b`
- `frontend/Packages/ProductData/RecoveryStaging.md`: `8f7d5540c14f57d641d1231822724c81b78e46d565f10ae495773b203c100672` (updated to document the observed inherited value)
- `frontend/Packages/ProductData/Package.swift`: `af05d50ccc8b2737076b9721357b8d4e476b22b3c8839d6ed3b5b852163d4446`

## Review findings

- Release exposes only explicit creation and verification of the private, versioned staging root. No release API copies or removes recovery contents, creates arbitrary stage payloads, or injects protection checks. It is not wired to the app, CloudKit, an app group or actual health storage. The DEBUG lifecycle writes only a constant synthetic payload whose independent source remains embedded in the executable, so cleanup is not an authorization to delete a real or sole recovery copy.
- Directory creation is exclusive, files are opened exclusively without following final-component symlinks, and the directory and each file are checked for Complete protection and backup exclusion before writing content. Fresh URLs are used for backup checks. Files are checked as regular, single-link files; contents, fixed names and ID-bound markers must match before cleanup. Errors contain no underlying paths or staged bytes.
- A parent flock serializes cooperating operations. The stage lease persists until process exit; cleanup holds the parent and stage locks through verification and unlinking of explicit recognized filenames, including the stage lock. Unknown entries, partial state, active leases, changed data or unverified attributes prevent cleanup. An interrupted cleanup deliberately leaves a partial stage that later cleanup refuses. Sync calls improve ordering but do not prove power-loss behavior. Path checks and advisory locks do not claim protection from malicious same-app processes racing file replacement.
- Implementer reports 36/36 host and 39/39 simulator tests, successful process-separated cleanup scenarios, and a Release build without synthetic APIs. The reviewer checked the source and frozen hashes; the separate tester must independently verify process contention, crash/interruption, path and protection failures, and Release exclusion.

Physical-device lock/unlock, actual backup/restore, real recovery and retention decisions, verified independent copies, migration, and health-data cleanup remain open. Backup exclusion is a platform hint, not proof of device backup contents. The fixture cannot substitute for the future real-data lifecycle and threat model.

During independent testing on macOS, setting the child fixture's exclusion value to false under an excluded parent removed the child's explicit exclusion attribute, but fresh resource-value reads still returned true. Clearing the parent yielded false for both. Therefore the original macOS child-reset experiment did not demonstrate an effectively false child value and cannot be counted as a successful rejection test. [Apple's backup guidance](https://developer.apple.com/documentation/foundation/optimizing-your-app-s-data-for-icloud-backup) describes directory exclusion for groups of files and says exclusion guides the system rather than guaranteeing backup contents. Physical-device behavior remains unverified.
