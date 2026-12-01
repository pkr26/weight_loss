# P2-01 protected-store bootstrap: independent re-review

**Verdict: GREEN for the revised, synthetic-only source revision below; separate independent testing is required.** The earlier review was reopened after the initial iOS tests observed changes during teardown and a SQLite vnode warning. No full phase or physical-device gate is passed.

The revised code retains each opened SwiftData `ModelContainer` and its exclusive file-lock descriptor for the process lifetime, including an attempted original open that later fails. It deliberately refuses a second open of the same store within that process; the OS releases the lock when the process terminates. The schema reference now has its own uniquely created app-private, Complete-protected and backup-excluded synthetic temporary directory, and its container is retained. Original SQLite/WAL/SHM are copied into another protected/excluded temporary directory for public Core Data schema-metadata comparison and a read-only SQLite structural check; neither the reference nor snapshot files are unlinked while their framework handles might remain live. The code checks current reference/snapshot sidecars and rechecks backup resource values without trusting a stale URL cache. Test-only directory injection and synthetic operations remain inside `#if DEBUG`.

This is a source review, not test execution. The independent tester must verify the exact revision on simulator with genuinely separate processes, simultaneous lock contention, process termination/relaunch, known and alien schema fixtures, live WAL and corruption preservation, backup flag changes, sidecar verification and Release exclusion. Physical-device data protection, lock behavior and actual backup/restore remain unverified. The platform backup-exclusion flag is a hint, not evidence of backup contents.

**Material limits:** this package is not integrated into the app and must not hold real health data. Temporary snapshot and reference artifacts are retained for the process lifetime and may remain until the OS purges them; repeated failed opens can accumulate synthetic artifacts and retained reference containers. A reviewed bounded-retention and recovery design is required before using it for real data. Metadata and `integrity_check` cannot prove semantic integrity or preservation under every later I/O/framework error. Future operations must separately protect newly created or replaced SQLite sidecars, and atomic record/receipt/outbox behavior, locked-device handling and complete P2 acceptance remain open.

| File | SHA-256 |
| --- | --- |
| `frontend/Packages/ProductData/Package.swift` | `0bcfb775aa6c5f1e124f1b90dc00890461ef9b295d07bc595677f419d3d7c70b` |
| `frontend/Packages/ProductData/Sources/ProtectedLocalStore/FixtureSchema.swift` | `fc632c53845c691ad0fa5f959ed7e51aa4d39f3c4336d27e9a95ab6cfe00492c` |
| `frontend/Packages/ProductData/Sources/ProtectedLocalStore/ProtectedFixtureStore.swift` | `463e1ea494cd51b7d8fcb5c787153f3244e652b19bd6279e5abad8c2bca78dae` |
| `frontend/Packages/ProductData/Tests/ProtectedLocalStoreTests/ProtectedFixtureStoreTests.swift` | `c11af6a4743802de2a9f7f525ae245d5bb046f64ce127de061aef18a34937a1e` |
| `frontend/Packages/ProductData/README.md` | `f511ce7ef142d63f010fc4c2bd7c2b25ef444a8e0f2854dcd83405eadfc7c573` |

---

## Earlier review and reopened finding

# P2-01 protected-store bootstrap: independent security review

**Verdict: REVIEW REOPENED; independent iOS tests found two original-SQLite byte changes and a SQLite vnode-unlinked warning.** The earlier bounded source review below is retained as history. The cause and safe container teardown remain under investigation; no final GREEN applies. This is a source review only. It is not an independent test, acceptance of P2, or approval to store health data.

The production initializer uses a fixed app-private Application Support path. The versioned synthetic SwiftData schema uses an explicit local URL with managed CloudKit disabled; the code rejects a group-backed configuration. An exclusive nonblocking file lock serializes cooperating openers. The code checks the directory, lock, marker, SQLite file and currently present WAL/SHM files for expected regular-file identity, backup-exclusion hints and Complete protection; errors invalidate the handle and are mapped to data-free errors. The custom directory, injected protection check and fixture read/write APIs are compiled only under `#if DEBUG`.

An initial review found two concrete gaps. First, repeated `URL.resourceValues` reads could use cached exclusion information: a local diagnostic observed a URL reporting `true` after a different URL changed the filesystem flag to `false`. The current verifier constructs a fresh URL and clears the resource-value cache before each read; the author added a distinct-URL regression. Second, a real incompatible SwiftData schema with the expected external marker was automatically migrated and changed the synthetic SQLite database. The current code copies the store and existing sidecars to an exclusively created protected/excluded scratch directory, compares public Core Data model version hashes and identifiers to a same-runtime V1 reference, and performs a read-only SQLite structural integrity check before opening the original. Newly appearing scratch sidecars are enumerated and verified. Scratch cleanup only removes expected regular files; interrupted or unexpected contents are not adopted or silently deleted.

These checks are deliberately conservative. Core Data metadata and SQLite integrity checking cannot establish semantic correctness or guarantee unchanged original bytes after every later framework or I/O failure. Backup-exclusion values are system hints rather than proof of an actual device backup. A crash can leave a protected/excluded preflight copy and blocks subsequent opens; a real-data staging retention, cleanup and recovery design remains necessary. The package is not connected to the app; later real-health operations need separately reviewed lifecycle, pre/post-write protection of newly created or replaced sidecars, and atomic record/receipt/outbox behavior. The simulator's injected verifier is not evidence of physical file encryption. iPhone lock/unlock, actual backup/restore and hardware protection remain unverified.

The separate independent tester must run on the exact frozen revision, including real alien-schema with expected marker, valid WAL and corrupt file preservation, reset exclusion via a distinct URL, scratch sidecars, strict simulator protection failure, synthetic reopen and Release seam exclusion. No test execution is claimed by this reviewer.

| File | SHA-256 |
| --- | --- |
| `frontend/Packages/ProductData/Package.swift` | `0bcfb775aa6c5f1e124f1b90dc00890461ef9b295d07bc595677f419d3d7c70b` |
| `frontend/Packages/ProductData/Sources/ProtectedLocalStore/FixtureSchema.swift` | `fc632c53845c691ad0fa5f959ed7e51aa4d39f3c4336d27e9a95ab6cfe00492c` |
| `frontend/Packages/ProductData/Sources/ProtectedLocalStore/ProtectedFixtureStore.swift` | `2bc6ff4dc5fa6be704e47ca73b5a00eee7afbfe0c978e159b53aaf67715bf30b` |
| `frontend/Packages/ProductData/Tests/ProtectedLocalStoreTests/ProtectedFixtureStoreTests.swift` | `38c4c3b651289d4dd787a0d2ea36a6f429b9eb580fbf04066e3df82045f455ac` |
| `frontend/Packages/ProductData/README.md` | `830ce0079d9611668e10b7af3929d990ec5e8b190a27ad104c6b5e2185ec1fd2` |

Relevant platform behavior: [SwiftData ModelContainer](https://developer.apple.com/documentation/swiftdata/modelcontainer), [Foundation resource value caching](https://developer.apple.com/documentation/foundation/url/resourcevalues(forkeys:)), and [Apple backup exclusion guidance](https://developer.apple.com/documentation/foundation/optimizing-your-app-s-data-for-icloud-backup).
