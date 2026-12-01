# Independent test: fresh V3 local reset gate

**Verdict: GREEN for the isolated, fresh-only V3 repository wrapper.** Independent security review preceded testing. This is not V2 migration, a complete account reset, health-data deletion, a server generation fence, or app-wide enforcement. Physical-device protection and the durable V3 workspace locator remain unverified.

## Frozen revision

The source hashes matched the review before and after the tests:

| File | SHA-256 |
| --- | --- |
| `FencedGuestRepositoryV3.swift` | `58e3866a7e13f9ac98662472b3de705ef043f85670054df169bf4b101e3eabb7` |
| `GuestLocalRepository.swift` | `85fb462eed4daf6da070a95a8a313ce098f3057b0819097fae9e170ab99a42f8` |
| `FencedGuestRepositoryV3Tests.swift` | `56fbeccfa9d16729c15616aa81b7f0e9f28d7027496a39fc367ed3b2e2d69209` |
| `FencedGuestRepositoryV3.md` | `307a6b594185ba81a8c3317c526efbc2cadf29523c5299028f49cdae1650b5cf` |
| `ProductData/Package.swift` | `af05d50ccc8b2737076b9721357b8d4e476b22b3c8839d6ed3b5b852163d4446` |

Testing used isolated ProductData and ProductCore copies; the copied package manifest added only independent worker targets. The complete ProductData suite passed **74/74 on macOS** and **78/78 on an iPhone 17e iOS 27.2 simulator**. An iOS simulator Release library build succeeded. Full logs and simulator result summary are in [independent-fixtures](independent-fixtures/).

## Independent process and actor results

- A real synthetic V2 repository was seeded by a separate process, then fingerprinted without following links. A newly created V3 workspace used the same supplied device ID and a distinct generated workspace ID; its record survived process exit and reopening with that exact pair. Wrong workspace, wrong device, and missing IDs could not open or adopt the existing V3 root. V2 bytes remained unchanged throughout V3 creation, reopening and reset; afterward V2 could still be opened. This last check deliberately demonstrates that V3 does **not** fence or migrate V2.
- Four independent asynchronous barriers paused V3 operations before and after underlying reads and writes. In each case, a concurrent owner reset returned busy while the operation was in flight; after that operation exited, reset succeeded and same-owner read and write were refused. A fresh process also received `fenced` and did not change the root. Detached SQLite/WAL/SHM copies inspected only after worker exit contained the pre-fence command receipt and no receipt for the post-fence write attempt. These tests cover the instrumented interleavings, not every possible scheduler or process failure.
- A separate process holding the V3 owner lease made another opener busy until the owner exited. The owner then terminated normally and the original record could be reopened. Five worker self-SIGKILL tests at intent creation, write, file/directory sync, rename and final directory sync were followed by fresh-process reopen. A pending state returned uncertain and an active intent returned fenced, without changing the existing V3 files. Process kill does not simulate sudden power loss.
- Injected failures after record, receipt and before save rolled back and a subsequent process applied the command once. An injected post-save failure returned indeterminate, invalidated the current engine, and a fresh process reconciled the same command as already applied. A malformed reset UUID was refused and did not fence subsequent ordinary work. Unknown, corrupt, partial, symlinked and hardlinked gate entries failed closed and were preserved along with outside sentinels.
- An independent verifier observed the pending file at zero length, mode 0600 and a fresh backup-exclusion value of true before intent bytes were written; an injected verifier failure left a zero-byte pending marker and subsequent reopen returned uncertain. On the simulator, explicitly clearing an active fence's exclusion produced a fresh false value and reopen failed without changing bytes. Synthetic protection callbacks and backup hints are not proof of physical Complete protection or actual backups.
- A Release type-check accepted the public V3 API. Separate negative checks rejected the synthetic initializer/barriers, injected methods and enums, and the package-internal controlled engine constructor. The worker was extended after the main matrix solely for the additional independent pending-protection probe; product source was unchanged.

All test workers exited before their task-owned host fixtures were removed. The dedicated simulator was shut down, deleted and confirmed absent. Existing SwiftData save-failure tests emitted synthetic paths in framework diagnostics, so framework-log redaction is not established. V3 requires a durable, trusted workspace-ID locator before app integration. Old V2, other consumers, older binaries, restored sandboxes, cross-device/server authorization, recovery cleanup, local/remote data deletion and physical erasure are outside this result.
