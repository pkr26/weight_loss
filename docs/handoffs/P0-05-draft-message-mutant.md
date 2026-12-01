# P0-05 draft-resolution message mutation

Native UI tests now verify the distinct food and Meds resolution messages and
that cancelling retains each draft. Independent
[review](../../evidence/P0-05-draft-message-mutant/independent-review.md) and
[testing](../../evidence/P0-05-draft-message-mutant/independent-test.md) passed.
The independent baseline passed both tests, while the exact campaign mutant
`mut_69668ca0fd4a462f` failed both intended visible-message assertions; the
installed mutant executable was verified.

This is a targeted kill in a later test revision. The original campaign report
is unchanged and has not been recomputed. Other survivors, no-coverage and
infrastructure failures and the full P0 phase gate remain open.
