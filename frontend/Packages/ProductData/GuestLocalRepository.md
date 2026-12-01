# Guest local repository foundation

This release-capable adapter is not connected to a user interface. It stores a
bounded opaque local record, its command receipt and a workspace-wide monotonic
revision counter in a single SwiftData save. Commands must be `localOnly` and
match the workspace and installation identity supplied at open. It has no cloud
outbox, transport, consent, account generation, or health-specific schema.
The V2 receipt stores opaque command, workspace and record IDs, applied status,
revision, and a versioned validation digest. It stores no historical payload or
occurrence timestamp. Identical replay returns `alreadyApplied` and the original
revision, even after later updates; read the current record separately. Reusing
a command ID with different semantic fields is a conflict. A save-attempt failure
is indeterminate and invalidates that actor.
Pre-save injected failures roll back pending changes. Reads and replays check
that receipt revisions form a contiguous sequence through the workspace clock
and that each current record's revision and reconstructed command digest match
its latest receipt; inconsistent state fails closed. Historical payloads and
timestamps are not stored directly in receipts; their digest can enable guessing.
Receipt pruning is not implemented by this component.
This full-receipt invariant is limited to the current foundation; it is not an
approved indefinite retention rule. Erasure, reset, deletion and compaction
need a separately reviewed migration and invariant that preserve privacy and
the required replay behavior.

Fresh creation and existing-store opening are distinct caller decisions. A
missing or partial store is not proof of a first installation. The store is
currently bound to its workspace and DeviceID, and rejects a changed DeviceID.
This is a temporary fail-closed limitation: rotating or reinstalling a device ID
must not change record identity, and requires a separately designed, reviewed
migration and recovery flow. Never respond to an open failure by silently
creating another workspace.

The app-private store is checked for Complete protection, backup exclusion,
recognized files and disabled CloudKit/app-group configuration. A process keeps
the store's exclusive lock and SwiftData container until it exits. Before
opening an existing store, the adapter copies SQLite and current sidecars into
a uniquely created, protected, backup-excluded app-private staging directory;
it verifies destination protection before copying bytes, compares the copy's
model metadata with a same-runtime reference, and checks SQLite integrity. It
never intentionally opens an unrecognized original for migration. Copies and
reference stores are retained, including on failure or crash; no automatic
cleanup or real-data retention/recovery policy is supplied. The synthetic
recovery staging scaffold does not authorize deleting these copies. This can
consume storage and requires a separately reviewed lifecycle before health data.

Protection and exclusion are checked around operations, but SwiftData may create
sidecars during an operation before the adapter can inspect them. Backup exclusion
is a hint and can be inherited from a directory. After a failed fetch or save,
the adapter makes a best-effort exclusion and protection check before returning;
an uncertain save still returns indeterminate and invalidates the actor. The copy preflight cannot prove
that every later I/O failure or framework action will preserve original bytes.
SwiftData/Core Data can emit framework diagnostics, including paths, on failure;
framework-log privacy for real data is unverified. Physical lock/unlock, backup
and restore, full recovery, device-ID rotation, deletion/reset and integration
with the real health store remain open. Do not connect this adapter to real
health data until these boundaries are resolved. Synthetic paths, verifier and
failure injection are DEBUG-only.

The validation digest is potentially sensitive: low-entropy input can be guessed
when associated command metadata is known. It is not anonymization, is retained
only in this protected local store, and is not exposed by the receipt API or
logged by this adapter. A future erasure policy must purge it as required. The
V2 path and schema are separate from V1; opening a V1 marker fails closed and
fresh V2 creation refuses a canonical V1 sibling. V1 files are not migrated or
deleted; their recovery and privacy cleanup need a separate reviewed plan.
This work does not establish secure deletion of old SQLite pages, WAL, staging
copies, backups, or V1 data.
