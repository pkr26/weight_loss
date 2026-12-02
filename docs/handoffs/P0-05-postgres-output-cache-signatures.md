# P0-05 PostgreSQL output cache signatures

The independent reviewer and tester approved
`8dc335c7d36c8c55c7856974df296c0974e90aaf`. Both reproduced the
complete verification report. The tester independently verified all
133 signatures using Ed25519 arithmetic, rejected 898 signature
variants and passed 60 verification controls.
[Independent review](../../evidence/P0-05-postgres-output-cache-signatures/independent-review.json)
· [Independent test](../../evidence/P0-05-postgres-output-cache-signatures/independent-test.json)

The authenticated metadata covers 128 descriptors for 125 image store
paths, including all 62 active owners in the survey. All signed
reference lists match the locked registry. The report retains the two
additional positive controls and all 124 lookup misses. The 61 reported
recipe hints and additional license attribution stay open.
[Verification report and replay](../../evidence/P0-05-postgres-output-cache-signatures/README.md)

The final verifier authenticates the archived container before bounded
decompression and handles a truncated stream with a controlled error.
The original independent findings remain archived.
[Initial review](../../evidence/P0-05-postgres-output-cache-signatures/initial-review.json)
· [Initial test](../../evidence/P0-05-postgres-output-cache-signatures/initial-test.json)
