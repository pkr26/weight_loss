# P2-01 V3 record validation during reopen

`P2-01-v3-reopen-record-validation` starts at `81d65b6` under D048. The
lead owns local storage. Separate reviewers and testers assess one final
revision. This component supports P2-01 and the protected local store.

An existing V3 workspace must pass record, receipt and revision validation
on its protected open-check copy before SwiftData opens the live database.
Use the existing SQLite metadata and integrity checks and reuse the read-only
snapshot configuration from recovery admission. Keep the direct V2 lookup
and replay contract. No store versions, data or wire formats change.
[V3 lifecycle](../handoffs/P2-01-v3-workspace-lifecycle.md)
· [Data and storage contracts](../data-and-sync.md)

Verify a valid existing store can reopen and replay. Verify internally
inconsistent synthetic records fail before returning a repository, preserving
the original file set and bytes. Test the owning V3 lifecycle in an isolated
process. Own the local repository, recovery snapshot helper, focused tests,
this brief, the handoff, evidence and coordinated ledgers. Actual device
protection and migration remain with their original work packages.
