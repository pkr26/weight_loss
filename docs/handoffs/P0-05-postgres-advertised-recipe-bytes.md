# P0-05 PostgreSQL advertised recipe bytes

Independent code review and testing approved
`b2bd565d0bf0c8a3fc2dc2772a6b4db4eb1554ba`. Both reproduced the exact
report. The tester passed 60 controls and rejected 200 modified
signature cases.
[Independent review](../../evidence/P0-05-postgres-advertised-recipe-bytes/independent-review.json)
· [Independent test](../../evidence/P0-05-postgres-advertised-recipe-bytes/independent-test.json)

All 40 available recipes matched the NixOS signatures, compressed
objects, NARs, text store addresses and input references. They declare
the 41 advertised store paths exactly once. Those declarations are
input-addressed. The report also preserves 21 earlier recipe misses.
Additional source and notice attribution remains open.
[Verification report and offline replay](../../evidence/P0-05-postgres-advertised-recipe-bytes/README.md)

The corrected replay accepts both plain and gzip receipts by their
contents. It rejects malformed compression and conflicting transport
records. Independent testing reproduced consistent outcome reporting
for honest failures and verified atomic destination creation. The
original findings and verdicts remain archived.
[Initial review](../../evidence/P0-05-postgres-advertised-recipe-bytes/initial-review.json)
· [Initial test](../../evidence/P0-05-postgres-advertised-recipe-bytes/initial-test.json)
