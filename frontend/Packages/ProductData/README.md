# Protected local store bootstrap

`ProtectedLocalStore` is a **synthetic-only** SwiftData bootstrap fixture. It is
not wired into the app and must not store real health records. It creates a
versioned fixture schema in a private Application Support subdirectory, chooses
an explicit store URL with managed CloudKit disabled, and rejects a group-backed
configuration. It checks the directory, marker, lock, SQLite store, and current
WAL/SHM files for backup-exclusion hints and Complete protection. Protection or
filesystem uncertainty makes the handle unavailable; it never silently deletes
or recreates an unrecognized store.

The exclusive lock and every opened SwiftData container are retained for the
**entire process lifetime**, including when a later post-open check fails.
SwiftData has no documented synchronous close guarantee, so a second open of
the same location in that process returns `busy` even after a handle is released.
The operating system releases the lock on process exit; a later process can
reopen after the checks below. Future real-data lifecycle and locked-device
handling need separate design and verification.

On reopen, the code copies the store and present sidecars into a newly claimed,
Complete-protected, backup-excluded app-private temporary directory. It compares
public Core Data entity-version hashes and version identifiers against a fresh
synthetic reference store on the same runtime, and runs SQLite integrity
checking on the copy. Snapshot and reference files remain in their unique
temporary directories for the process lifetime: Core Data does not document a
synchronous metadata-reader close, and reference containers may retain SQLite
handles. Do not delete these files while the process runs. The OS may purge them
after process exit; otherwise synthetic artifacts can accumulate. An unknown
entry inside the persistent store is never adopted or removed. This is not a
real-data staging retention or recovery policy.

The checks reduce silent migration and corruption risks; they do **not** prove
semantic correctness or guarantee original bytes survive every later I/O or
framework failure after SwiftData opens the original. A real-health store needs
a separately reviewed protected recovery/snapshot and retention design before
use. Backup exclusion is a system hint, not evidence about an actual device
backup; real iPhone backup/restore, file protection and locked-device tests are
still pending. Future operations must verify newly created or replaced SQLite
and sidecar files; this bootstrap does not establish the atomic record/receipt/
outbox invariant.

The custom test directory, injected protection verifier and synthetic write/read
operations are compiled only in DEBUG. The platform verifier remains fail-closed
when the simulator does not expose file-protection attributes. The test seam is
for synthetic fixtures and is not evidence that actual device encryption works.

From this directory, `swift test --scratch-path /tmp/product-data-test` runs the
macOS synthetic suite. For controlled cleanup, set `WL_P2_TEST_ROOT` to a newly
created child of the process temporary directory and remove that test-owned root
only after the test process exits. iOS simulator testing uses the `ProductData`
Xcode scheme; neither simulator nor host tests replace physical-device verification.
