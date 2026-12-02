# P0-05 PostgreSQL NSS source recipe and fixed output signature

Independent code review and testing approved
`59391a644b877cd326ce9ab6da53c2c730183e59`. Both reproduced the report
and independently verified both Ed25519 signatures. Testing passed 59
focused controls and 12 cryptographic mutation checks.
[Independent review](../../evidence/P0-05-postgres-nss-source-recipe/independent-review.json)
· [Independent test](../../evidence/P0-05-postgres-nss-source-recipe/independent-test.json)

The selected recipe bytes match the compressed object, signed NAR, text
store address and all six declared input references. The recipe declares
NSS `NSS_3_117_RTM`, its exact upstream archive and the root-strip hook.
Its fixed `out` term matches the signed recursive source path and hash.
The separately signed descriptor records a 190,466,784-byte NAR and
its unsigned alternate derivation hint. The source tree and notices
require separate verification.
[Verification report and replay](../../evidence/P0-05-postgres-nss-source-recipe/README.md)

The final verifier binds the exact candidate owner and source coordinates
and handles malformed nested receipts. The initial findings and verdicts
remain archived.
[Initial review](../../evidence/P0-05-postgres-nss-source-recipe/initial-review.json)
· [Initial test](../../evidence/P0-05-postgres-nss-source-recipe/initial-test.json)
