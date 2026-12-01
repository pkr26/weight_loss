# P0-05 detached mutation approval

The mixed gate now reads both independent approval digests from the workspace
file referenced by phase status. This lets the gate approve a mixed report
with a Python component that fingerprints `docs/status.json`. Both digests,
scope, inventory, freshness, threshold and package acceptance remain required.
[Approval record](../../config/mutation-approval.P0.json) · [Independent code review](../../evidence/P0-05-detached-mutation-approval/independent-review.json)

An independent tester passed all 169 script regressions, including 44 phase
gate cases. The extra synthetic fixture also proved that writing approval
alone preserves the status digest, and that changed status, substituted plan or
result, and an outside-workspace approval file are rejected.
[Independent test](../../evidence/P0-05-detached-mutation-approval/independent-test.txt)

The actual P0 approval remains empty. The gate source and tests changed, so the
earlier four-tool report is archived evidence. Refresh it before closing P0 and
retain the input snapshot on which the final check passes. No product migration
applies.
