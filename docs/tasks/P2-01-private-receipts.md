# P2-01 minimize local replay receipts

The unintegrated guest repository V1 stores historical record payloads and
occurrence times in replay receipts. Before it can handle real health data,
replace this with a versioned, content-minimized receipt contract: retain only
opaque command/workspace/record IDs, revision/status and a validation digest
needed for replay. Do not retain historical record payloads or occurrence
timestamps in receipts. An identical replay returns a clear already-applied
receipt without presenting an old payload as the current record; callers can
read the current record separately. Conflicting command reuse must still fail.

Use an explicit V2 schema/path or reviewed migration that never silently
modifies unknown or existing V1 data; do not delete V1 files. Preserve atomic
record/receipt/clock commits, workspace isolation, localOnly no-outbox,
version/corruption checks, generic errors and process locks. Do not imply a
complete erasure/receipt retention policy or claim secure physical deletion of
SQLite free pages. No UI/real-health integration or cloud behavior in this
component.

Independently test normal saves, replay after later edits, conflicts, rollback,
restart, V1 safety and schema inspection proving no historical payload/time
columns in V2 receipts. Real-device protection, real-data recovery/retention,
reset/delete and complete phase gates remain open. Security review then separate
test are required.
