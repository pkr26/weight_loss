# P2-01 V3 record validation during reopen

An existing V3 workspace validates record, receipt and revision consistency
against a protected read-only copy before the live SwiftData store opens.
Inconsistent stores are refused before a repository is returned. The change
reuses the recovery snapshot configuration and preserves V2 behavior.
[Protected store](../../frontend/Packages/ProductData/Sources/ProtectedLocalStore/GuestLocalRepository.swift)

Separate code review and testing approved
`716d70d49a1e37fa51dd983aeb820f7ef369456c`. All 87 ProductData tests passed
in the full offline command and in a separate direct repeat. Fresh processes
reopened valid data and refused SQLite-integrity-valid corruption without
altering live files. Disabling the preflight reproduced the premature owner
return. An intermittent failure creating a recovery staging root reproduced
on the preceding revision before snapshot validation.
[Implementation checks](../../evidence/P2-01-v3-reopen-record-validation/implementation-checks.json)
· [Code review](../../evidence/P2-01-v3-reopen-record-validation/independent-review.json)
· [Independent test](../../evidence/P2-01-v3-reopen-record-validation/independent-test.json)

There is no schema or data migration. App integration, V2 migration,
recovery and physical-device verification remain open. D048 permits local
P3 work whose actual dependencies are ready.
[Execution sequence](../phase-execution.md)
