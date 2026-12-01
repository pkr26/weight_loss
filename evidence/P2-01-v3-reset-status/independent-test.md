# Independent test: V3 reset-intent status observation

**Verdict: GREEN for the bounded read-only local status observer.** Independent security review preceded execution. The result is a snapshot that can become stale immediately after its locks are released; it is not permission to erase or clean up anything, proof of a recoverable copy, a reset completion receipt, anti-rollback protection, or an account/server fence.

## Frozen revision

SHA-256 hashes matched the reviewed candidate before and after independent testing:

| File | SHA-256 |
| --- | --- |
| `V3WorkspaceLifecycle.swift` | `cfa04097ae152a820661db15d53954a9662fb7167b704cef52142d1aca4ac1fc` |
| `FencedGuestRepositoryV3.swift` | `697dc2d13f2a25206e1ae18a3566feb82d227c7044895468a10f49348f7fa231` |
| `V3ResetStatusTests.swift` | `e60cbada44e76cd9828ce48cdd61a598d067509e475655d7603fbd5a1bbd336b` |
| `V3ResetIntentStatus.md` | `063e68099f5d544c9de13f62ef6f36df5d9d10d920a5b1db98646f04f5bd3afc` |
| `ProductData/Package.swift` | `af05d50ccc8b2737076b9721357b8d4e476b22b3c8839d6ed3b5b852163d4446` |

The independent workspace contained copies of ProductCore and ProductData; only its package manifest added test-worker targets. Complete ProductData regression passed **84/84 on macOS** and **88/88 on an iPhone 17e iOS 27.2 simulator**. The iOS simulator Release library build passed.

## Independent results

- Separate processes seeded genuine synthetic V2 and V3 stores and an unrelated synthetic recovery-copy sentinel. With the V3 owner exited, repeated observations returned `noIntentMarkerObserved`; after another process recorded reset, a fresh observation returned its exact operation ID and V3 open returned fenced. This deliberately demonstrates that the first observation was stale. For each observation, a no-follow recursive snapshot compared directory inventory, type, device/inode, link count, mode, mtime, size and file hashes across the V2 store, locator, V3 store and unrelated recovery sentinel. No observable file change, new preflight directory, deletion or replacement occurred. Source review found no SQLite/Core Data opening in the status path; unchanged files alone would not prove absence of all read-only framework calls.
- A live V3 owner process caused status to return busy. Dropping the actor reference while keeping its process alive still returned busy; after process exit the status succeeded, consistent with process-lifetime retained leases. For each of the locator, owner and private repository locks, a paused status reader blocked a competing reader. A self-SIGKILL at that lock boundary released its locks; a fresh process could observe the same state without changing the synthetic tree.
- A genuine V3 reset owner was killed at each of five pending/rename/sync boundaries. After process death, separate observers returned pending-needs-review for pending markers and the recorded operation for active markers; every inspected tree remained unchanged. SIGKILL exercises process exit only, not sudden power failure or physical durability.
- Missing locator/workspace/store, a future locator, foreign device or workspace, mismatched repository identity, unexpected files, invalid active UUID, malformed active marker, both pending and active markers, and symlink/hardlink substitutions were refused while preserving all known bytes and outside sentinel. An injected protection-verifier failure on an active marker or repository marker returned an error without mutation. On simulator, clearing the active marker's backup-exclusion flag produced a fresh observed false value and status refused the state without changing it. These tests use synthetic protection verification; an exclusion hint is not proof of backup contents or hardware encryption.
- Release type-checks accepted the intended public status API and rejected the DEBUG synthetic initializer and status-boundary enum, the package-internal status entry point, and a nonexistent clear API. Existing SwiftData save-failure regression tests emitted synthetic file paths in framework diagnostics; framework-log redaction is not established.

Logs, worker sources, no-follow snapshot and corruption scripts, backup toggle, Release probes and iOS result summary are retained in [independent-fixtures](independent-fixtures/). All independent processes exited before task-owned host fixtures were removed. The dedicated simulator was shut down, deleted and confirmed absent. Status verifies marker, identity, layout and reported attributes within its reviewed scope; it does not validate actual SQLite contents, recover a store, establish that a copy is redundant, prevent restored older locator/workspace pairs, delete user data or establish physical-device protection.
