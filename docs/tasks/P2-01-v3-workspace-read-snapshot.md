# P2-01 V3 workspace read snapshot

`P2-01-v3-workspace-read-snapshot` starts at `7c12452` under D048. The lead
owns the protected repository change. Independent code review and testing
use its final revision. The change contributes to `enh.local_guest`.

Read the current committed records and revision of a V3 guest workspace
as one validated snapshot. Reuse the protected read and owner lifecycle
checks. Return records in revision order. An empty workspace has no
recorded revision. Replay leaves the snapshot intact. Never return a
snapshot after the owner or protected storage fails verification.
[Existing V3 lifecycle](../handoffs/P2-01-v3-workspace-lifecycle.md)
· [Local data contract](../data-and-sync.md#2-identity-and-base-fields)

Own the V3 and underlying repository sources, scoped tests, this brief,
handoff, evidence and coordinated ledgers. Verify current records, stable
ordering, empty values, idempotent replay and the reset fence in synthetic
host data. There is no schema migration. App integration, retention and
physical protection retain their separate acceptance work.
