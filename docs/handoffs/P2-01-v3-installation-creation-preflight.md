# P2-01 V3 installation preflight for workspace creation

V3 workspace creation now reloads the installation identity before writing
the locator or workspace. A missing, busy or different identity leaves both
paths unused. Creation can be explicitly retried once the original identity
is available. A failure after the creation marker is written still preserves
the interrupted locator for recovery. The owner keeps its later identity
check before it opens or creates storage.
[Lifecycle source](../../frontend/Packages/ProductData/Sources/ProtectedLocalStore/V3WorkspaceLifecycle.swift)

Separate code review and testing approved
`6955b6359c8a662aaac49269b554b3567b98a72b`. The offline foundation command
passed 86 ProductData tests. Independent tests exercised real persisted
synthetic identity files for early rejection, retry and an identity change
after the initial marker. Removing the early check caused the expected
failure. Both probes passed after restoration. The unsigned iOS Simulator
Release build also passed.
[Implementation checks](../../evidence/P2-01-v3-installation-creation-preflight/implementation-checks.json)
· [Code review](../../evidence/P2-01-v3-installation-creation-preflight/independent-review.json)
· [Independent test](../../evidence/P2-01-v3-installation-creation-preflight/independent-test.json)

There is no data migration. Existing-store validation, app integration,
recovery, and physical protection retain their acceptance work.
[Execution sequence](../phase-execution.md)
