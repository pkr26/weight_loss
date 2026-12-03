# P2-01 V3 installation preflight for workspace creation

`P2-01-v3-installation-creation-preflight` starts at `f521c90` under D048.
The lead owns local lifecycle implementation and separate review and testing
use its final revision. This component contributes to P2-01 and SEC-001.

A lifecycle created for an unavailable or different installation must refuse
new workspace creation before it writes a locator directory, intent marker or
workspace. The existing protected installation reader and V3 owner admission
are the implementation dependencies. Production uses the installed identity
reader. Host tests use a Debug identity seam and owned synthetic paths.
[Existing lifecycle evidence](../handoffs/P2-01-v3-workspace-lifecycle.md)
· [Data lifecycle](../data-and-sync.md)

Test unavailable and mismatched identities, retry after restoring identity,
and an identity change after the creation marker is written. The last case
preserves the interrupted locator and requires recovery review. Keep the
owner's later device check so it can detect a change during creation.
No data migration, real records, provider, or device protection claims follow.

Owned paths are V3 workspace lifecycle code and tests, this brief and handoff,
evidence, the implementation plan's phase-order wording and shared ledgers.
