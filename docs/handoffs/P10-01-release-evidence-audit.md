# P10-01 audit release evidence declarations

`make release-evidence` reports phase acceptance, mandatory requirement
coverage, physical-device status and structured review and test pairs.
Matched pairs record two named actors, one full revision and both green
verdicts. Older evidence formats are listed for manual reconciliation.
An incomplete or contradictory structured pair returns an error.
[Release evidence report](../../scripts/report_release_evidence.py)

Separate code review and testing approved
`48621d5715352912ca2f0a558b8e2fda1feb929c`. At that revision the audit
matched 17 pairs and listed 192 for manual review. All 11 formal phase
acceptances remained pending, with 0 of 108 mandatory requirements verified
and P10-03 planned. The independent tester rejected all 11 receipt controls
and an altered ledger without changing their files.
[Implementation checks](../../evidence/P10-01-release-evidence-audit/implementation-checks.json)
· [Code review](../../evidence/P10-01-release-evidence-audit/independent-review.json)
· [Independent test](../../evidence/P10-01-release-evidence-audit/independent-test.json)
· [Initial findings](../../evidence/P10-01-release-evidence-audit/initial-review.json)

The environment showed no valid code-signing identity. Signed hardware
verification, integrated requirement acceptance, and external reviews remain
open. The audit reads declarations and leaves phase acceptance to its owning
gates. There is no data migration or deployment.
[Device evidence](../deferred-device-verification.md)
