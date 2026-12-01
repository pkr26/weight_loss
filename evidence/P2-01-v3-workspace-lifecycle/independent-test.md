# Independent test: V3 workspace locator and lifecycle

**Verdict: GREEN for the bounded, fresh-only locator component.** The independent security review preceded these tests. This component does not migrate or fence V2, complete reset/deletion, prevent rollback of a mutually consistent old sandbox snapshot, or establish physical-device protection or app-wide readiness.

## Frozen revision

SHA-256 hashes were checked against the reviewed source before and after testing:

| File | SHA-256 |
| --- | --- |
| `V3WorkspaceLifecycle.swift` | `a94f7cdda7c383b7db041a6d4698193fea4577fa74aadd584bd40fc9f543c633` |
| `FencedGuestRepositoryV3.swift` | `239fc6b90d19487aa2fb64c6c36b9193d742a8fd6cac1049858fd974dfa64cb5` |
| `V3WorkspaceLifecycleTests.swift` | `12183cbab38d550ce67807decc5523a4ce1e058fe4ce7eabe8312c1ceb77f63e` |
| `V3WorkspaceLifecycle.md` | `47fdbe359518f46872bee14c2fe956e8a9fd89e945fe81a85e3864047cf4d83d` |
| `ProductData/Package.swift` | `af05d50ccc8b2737076b9721357b8d4e476b22b3c8839d6ed3b5b852163d4446` |

Tests used isolated copies of ProductData and ProductCore; the copied manifest added independent worker targets only. Full ProductData regression passed **79/79 on macOS** and **83/83 on an iPhone 17e iOS 27.2 simulator**. The iOS simulator Release library build succeeded. Logs and result summary are in [independent-fixtures](independent-fixtures/).

## Independent results

- A separate process seeded a real synthetic V2 repository. Explicit V3 creation produced a distinct workspace ID with the supplied existing device ID; another process reopened the exact V3 binding and read its synthetic record. Wrong device was refused without changing locator or workspace. Repeated fresh creation was refused. V2 files were unchanged throughout creation, reopen and V3 reset, and V2 remained openable afterward; this proves preservation in the tested scenarios and explicitly demonstrates V2 is not fenced or migrated.
- A V3 reset was accepted by the owner; a new lifecycle process then received `fenced` and could not recreate the workspace. With an owner still alive, another process's reset received busy; after owner exit the reset succeeded and later open was fenced. A creator held after locator fsync excluded another opener and creator; after exit the exact published workspace reopened. Two simultaneous creators produced one published workspace and one refusal.
- Actual worker self-SIGKILL was exercised at **all 12** DEBUG creation checkpoints: directory, lock, before/after started-marker publication and sync, before/after V3 creation, locator creation/write/sync, rename and final directory sync. Each was followed by a new process. Partial and orphaned states were refused and preserved; after locator rename or final directory sync, the already-published binding reopened. V2 remained byte-identical throughout. Repeated create never overwrote the residue. These observations cover process death, not power-loss or APFS durability.
- A V3 workspace whose locator was moved aside was not silently adopted or recreated. Conversely, after moving a complete V3 root aside, the locator could not recreate a missing workspace. The moved synthetic copy, all remaining state and V2 bytes were preserved. Pending, absent, corrupt and future locator markers, altered started marker, a locator containing a foreign workspace ID, unknown entries, symlink and hardlink replacements all failed closed without changing existing bytes or the outside sentinel.
- At the DEBUG verification callback, the locator pending file was empty, mode 0600 and freshly reported backup-excluded before locator bytes were written. An injected verifier failure produced an indeterminate result and preserved an empty pending marker that subsequent open/create did not adopt. On simulator, a previously working locator was changed to a freshly observed false backup-exclusion value; reopen then failed and preserved locator and workspace. Synthetic protection injection and backup hints do not establish hardware encryption or actual backup behavior.
- A positive external Release type-check accepted the production lifecycle API. Separate negative compilations rejected the direct V3 initializer, synthetic paths and callbacks, injected create method and DEBUG boundary enum. Production identity bootstrap, current-device protection on hardware, restoration and whole-sandbox anti-rollback were not established by these synthetic test seams.

Process source files, scripts, logs, Release probes, backup-toggle probe and simulator summary are retained in [independent-fixtures](independent-fixtures/). All test workers exited before task-owned host fixtures were removed; the dedicated simulator was shut down, deleted and confirmed absent. Existing SwiftData save-failure tests emit synthetic file paths in framework diagnostics, so framework-log redaction is not established. Intentional partial/orphan preservation can require a separately reviewed recovery process; it is not evidence of successful migration, durable erasure or user-facing recovery.
