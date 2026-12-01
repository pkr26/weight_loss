# Synthetic atomic command fixture

`SyntheticAtomicCommandStore` is a separate **DEBUG-only** SwiftData fixture;
it uses a different schema and store from the protected bootstrap above. It is
not connected to the application, cannot be used as a health repository, and
does not perform consent, authorization, cloud delivery or synchronization.
An exclusive lock and container remain held for process lifetime, preventing a
second actor or process from opening that fixture concurrently.

The actor stages a synthetic integer record, a receipt, and (for a non-local
test scope) an outbox row on one context with autosave disabled, then invokes one
save. `localOnly` never inserts an outbox row. The receipt fingerprint includes
the workspace, command and device IDs, occurrence instant, scope, record ID and
synthetic value in a deterministic, versioned encoding. A matching command ID
and fingerprint returns `replayed`; differing fields return `conflictingCommand`.
That digest is an idempotency aid for synthetic fixtures, not encryption or a
claim that small-value hashes conceal health information.

Injected failures before the save roll back pending changes. Errors at or after
the save boundary return `indeterminate`: callers must inspect/retry rather than
assume rollback. Tests include an actual save attempt against a SwiftData store
configured read-only, and synthetic fault injection at each stage. SwiftData
may emit framework diagnostics including a synthetic file path on failure; the
fixture's own errors contain no input values, but framework-log redaction is
not established. The store is not a recovery, migration, file-protection, or
real-data security solution. Power-loss and disk-failure behavior require separate
evidence and are not established by these fixture tests.

For an existing synthetic fixture, the marker alone is insufficient. Under the
exclusive lease, a detached SQLite and sidecar copy is checked against model
metadata from a freshly created same-runtime reference store and is subjected
to SQLite's integrity check before the original is opened. Unknown metadata or
an invalid copy fails closed. This cannot guarantee preservation after a later
SwiftData open or an I/O failure, and it does not authenticate against an actor
able to replace both the synthetic fixture and its marker. Reference containers
and scratch copies are deliberately retained for process lifetime because
framework teardown is not synchronously observable; crashes may leave synthetic
copies behind for the OS to purge. This is not a retention or recovery policy for
real data. A new process is required to reopen the fixture.
