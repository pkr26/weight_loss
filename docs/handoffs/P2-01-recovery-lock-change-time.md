# P2-01 recovery lock identity

The recovery staging lock now accepts a change-time discrepancy between
descriptor and path snapshots of the same protected, single-link file.
Identity and modification checks stay in force. SQLite source validation
still detects a change-time difference and refuses the candidate.
[Recovery source](../../frontend/Packages/ProductData/Sources/ProtectedLocalStore/RecoveryAdmission.swift)
· [Original diagnostic](../../evidence/P2-01-recovery-lock-change-time/baseline-lock-diagnostic.txt)

Separate code review and testing approved
`fedd29eac3d749de6f34f995acca843f725625a6`. Each host run passed all 88
ProductData tests and 220 focused cases in 20 separate processes. Independent
filesystem tests detected both restoring the false lock check and weakening
the source check. Both passed after restoring the final code.
[Implementation checks](../../evidence/P2-01-recovery-lock-change-time/implementation-checks.json)
· [Code review](../../evidence/P2-01-recovery-lock-change-time/independent-review.json)
· [Independent test](../../evidence/P2-01-recovery-lock-change-time/independent-test.json)

The probe identified the differing metadata field. The source of the change
remains undetermined. No schema or data migration is required. Existing
recovery, app integration and physical checks retain their acceptance scope.
