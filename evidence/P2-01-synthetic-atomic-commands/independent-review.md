# P2-01 synthetic atomic-command fixture: independent security review

**Verdict: GREEN for this bounded synthetic-only source revision.** This is a source review, not an independent test, phase acceptance, or approval to store user health information.

The fixture and its public test APIs are enclosed by `#if DEBUG` and are not wired into the app. An actor serializes commands for a test-owned temporary store; an exclusive process-lifetime file lock prevents a second cooperating opener while SwiftData may still hold the store. Each command stages one synthetic record change, one receipt and, for a non-local test scope, one synthetic outbox row on a single context with autosave disabled, followed by one `save()`. A `localOnly` command does not insert an outbox row. This classification is not permission to transmit; the row is not a production delivery mechanism.

The receipt fingerprint uses versioned, sorted-key encoding and includes workspace, command and device IDs, occurrence instant, scope, record ID and synthetic value. An existing ID with the same fingerprint returns `replayed`; a mismatch is a generic conflict. Pre-save injected errors call rollback; errors from the save attempt onward return `indeterminate` rather than promising rollback. The fingerprint is an idempotency aid, not encryption or evidence that small-value hashes hide health information.

A matching external marker is not treated as proof of a physical store schema. Before reopening an existing fixture, the code checks metadata and SQLite structural integrity on a copied store against a separately created same-runtime synthetic reference. Reference containers and snapshot paths are retained for the process lifetime because framework teardown is not synchronously observable. The previous protected bootstrap source remains unchanged; the package manifest adds the local ProductCore dependency.

**Limits:** the fixture uses temporary test-owned paths and does not establish the protection or backup exclusion of real health records. Its scratch helper sets Complete protection and backup-exclusion values but does not independently verify actual file-protection attributes; physical encryption or backup behavior is not established. Synthetic artifacts and reference containers can accumulate until process exit or OS cleanup. Metadata and SQLite integrity checks do not prove semantic correctness, authenticate a marker, or guarantee preservation under every later I/O failure. Actual health-store recovery, crash/power-loss behavior, migration, real consent and authorization, transport, and a production outbox remain open. SwiftData itself may log a synthetic file path on save failure; framework diagnostic redaction is not verified.

The separate independent tester must verify actual save failure and persisted state from a fresh process, each pre-save rollback and post-save indeterminate behavior, exact replay and conflicting reuse including local-only-to-cloud changes, concurrent duplicate commands, synthetic outbox contents, same-marker alien schema and WAL preservation, cross-process lock/relaunch, and Release exclusion. No test execution is claimed by this reviewer.

| File | SHA-256 |
| --- | --- |
| `frontend/Packages/ProductData/Package.swift` | `af05d50ccc8b2737076b9721357b8d4e476b22b3c8839d6ed3b5b852163d4446` |
| `frontend/Packages/ProductData/Sources/ProtectedLocalStore/SyntheticAtomicCommandStore.swift` | `14c98ebff39e695d92d3385932e9e05b01d33f47308850a2aee8f1332966209c` |
| `frontend/Packages/ProductData/Tests/ProtectedLocalStoreTests/SyntheticAtomicCommandStoreTests.swift` | `5734ec1d6acded6f1daa2dbf1ca5cc05926218301d265b0896b4d77af35dddb2` |
| `frontend/Packages/ProductData/AtomicFixture.md` | `ce150a46c97df935243030b7b83c57e5fb209fe128663ba2278db066799290e5` |
| unchanged protected bootstrap source | `463e1ea494cd51b7d8fcb5c787153f3244e652b19bd6279e5abad8c2bca78dae` |

Apple documents the behavior and limitations of [SwiftData save](https://developer.apple.com/documentation/swiftdata/modelcontext/save()) and [rollback](https://developer.apple.com/documentation/swiftdata/modelcontext/rollback()).
