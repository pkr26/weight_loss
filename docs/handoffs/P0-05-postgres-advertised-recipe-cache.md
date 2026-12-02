# P0-05 PostgreSQL advertised recipe cache lookup

Independent code review and testing approved
`b281f3e5791a9ab76295b54c574148017c48f102`. Both replayed all 124
retained responses. The tester passed 46 controls and independently
reconciled the 65 hint observations, 62 output paths and 61 exact
recipe paths.
[Independent review](../../evidence/P0-05-postgres-advertised-recipe-cache/independent-review.json)
· [Independent test](../../evidence/P0-05-postgres-advertised-recipe-cache/independent-test.json)

NixOS returned 40 matching text-address descriptors covering 41 output
paths. Supabase returned HTTP 404 for all 61 recipes. NixOS also missed
the remaining 21. Both positive controls passed. Recipe signatures,
bytes and declared output associations remain open for this scope.
[Lookup report and replay](../../evidence/P0-05-postgres-advertised-recipe-cache/README.md)

The final lookup validates the expected primary cache signers and each
positive control's path and original registry status. The initial test
found four mismatched signer or control combinations that passed
grouping. Those cases now reject and both initial verdicts remain archived.
[Initial review](../../evidence/P0-05-postgres-advertised-recipe-cache/initial-review.json)
· [Initial test](../../evidence/P0-05-postgres-advertised-recipe-cache/initial-test.json)
