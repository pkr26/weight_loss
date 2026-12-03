# P0-05 PostgreSQL Linux-PAM and LZ4 source notices

The exact ARM64 Postgres search roots for `libpam.so.0` and `liblz4.so.1`
now have verified candidate source and notice associations. The selected
output archives match the locked owner receipts. Signed cache objects bind
the matching recipe declarations, both source trees and the declared LZ4
patch. Two pinned upstream archives reconstruct the same source-tree
digests. Ten notice files include PAM's separate `libpamc/License` and
LZ4's library notice. [Verification](../../evidence/P0-05-postgres-pam-lz4-notices/verification.json)
· [ELF and search roots](P0-05-postgres-server-dependencies.md)

Both registered package recipes returned HTTP 404 from the two observed
caches. The available recipes are separate declarations for the matching
output paths. Exact registered-build provenance, runtime loader resolution,
remaining dependency triage and any distribution review remain open.
[Cache observations](../../evidence/P0-05-postgres-pam-lz4-notices/registered-cache-misses.txt)

Separate code review and testing were green on
`5765d450ac9b60737417bdfd1af24f287482ce5b`. The tester reproduced the
report byte for byte, independently checked the two cached library SONAMEs
and source trees, and rejected all 21 altered-input cases. The corrected
verifier pins the prior receipts and acquisition bytes, validates the actual
ELF directory and full owner identity, and rejects optimized Python.
[Code review](../../evidence/P0-05-postgres-pam-lz4-notices/independent-review.json)
· [Independent test](../../evidence/P0-05-postgres-pam-lz4-notices/independent-test.json)
· [Initial findings](../../evidence/P0-05-postgres-pam-lz4-notices/initial-findings.json)

To replay from the repository root with Python and `cryptography` available,
run `python3 -I -B evidence/P0-05-postgres-pam-lz4-notices/verify.py`.
The verifier uses the archived evidence offline. No application, schema or
deployment migration is required. Remaining work includes the Edge runtime
and linked-dependency notice triage and the complete P0 mutation report.
[Verifier](../../evidence/P0-05-postgres-pam-lz4-notices/verify.py)
