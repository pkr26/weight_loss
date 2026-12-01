# P2-01 protected guest local repository

Implement a narrow release-capable guest local repository foundation in
ProductData, not yet connected to UI. Use the existing WorkspaceID, DeviceID
and local command types. Support a bounded, versioned local-only record envelope
and atomically persist its mutation and command receipt in the same SwiftData
transaction. Identical command replay must return its prior semantic result;
conflicting reuse must fail. Local-only commands must never create a cloud
outbox entry, fabricate an account generation, or authorize transport.

Use a versioned app-private store, Complete protection and backup-exclusion
verification, CloudKit/app-group disabled, actor isolation, strict workspace
separation, and safe errors. Carry forward the protected-bootstrap findings:
no automatic migration of unrecognized stores, process-lifetime container/lock
ownership, and no deletion of active, unfamiliar or sole recovery copies.
Design protected staging ownership and conservative crash/cleanup behavior
explicitly; do not pretend that the synthetic-only scaffold is a real-data
recovery policy. Preserve previous records on failed pre-save work; a save
failure whose commit status is unknown is indeterminate and must be reconciled.
Do not wire to real user health UI before lifecycle, recovery and app integration
are reviewed. No cloud, consent, export/reset or complete P2 claim.

Use synthetic fixture records for real SwiftData tests, including create/read,
process restart, concurrent commands, cross-workspace isolation, exact replay
and conflict, protection/corruption/unknown schema, pre-save rollback and
indeterminate failure. iOS simulator verifier seams must be DEBUG-only; keep
physical iPhone protection and backup verification deferred. Have an independent
security reviewer and separate tester review the frozen code before advancing.
