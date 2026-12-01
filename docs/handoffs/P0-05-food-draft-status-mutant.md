# P0-05 food-draft status mutation

The native UI test checks the food draft's retained, session-saved and
edited-again status. Independent
[review](../../evidence/P0-05-food-draft-status-mutant/independent-review.md)
and [testing](../../evidence/P0-05-food-draft-status-mutant/independent-test.md)
passed. The baseline passed, while exact campaign mutant
`mut_ad36308b37a52b26` failed the intended visible status assertions. Installed
app and test runner hashes were verified on clean simulator installations;
neighboring regressions passed.

This targeted kill belongs to a later test revision. The original campaign
report has not been recomputed, and the P0 phase gate remains open.
