# P0-05 identity-clear survivor investigation

The native UI test now checks clearing an identity, retaining the cleared draft
state, navigating to History and reopening the identity review. Independent
[review](../../evidence/P0-05-identity-clear-survivor/independent-review.md)
and [testing](../../evidence/P0-05-identity-clear-survivor/independent-test.md)
passed for the behavioral test.

The exact `confirmIdentityClear` false-to-true mutation passed that test in
both the implementer's and tester's isolated simulator runs. The tester
verified that the installed mutant binary differed from baseline. The
mutation remains a survivor; this experiment neither kills it nor proves it
equivalent in every possible interaction. The original 66-candidate campaign
report remains unchanged and the P0 phase gate remains open.
