# P0-05 PostgreSQL unresolved owner output index

Independent code review and testing were green on
`66e55479fe8c6c724aed0bbd53d06cbe5e4348bf`. Both reproduced the report
byte for byte. The tester passed 90 controls and independently
reconstructed the image registry and all 5,924 recipes.
[Independent review](../../evidence/P0-05-postgres-unresolved-owner-index/independent-review.json)
· [Independent test](../../evidence/P0-05-postgres-unresolved-owner-index/independent-test.json)

The index contains 7,687 declared outputs over 7,404 store paths. Of
the 144 owners without a registered derivation, 17 have one matching
declaration, one Keyutils owner has two and 126 have none. All 34 owners
whose registered recipe remains absent have one alternate matching
declaration. The evidence preserves their registered state, candidate
recipe identities and unresolved source and license attribution.
[Index and replay](../../evidence/P0-05-postgres-unresolved-owner-index/README.md)

The final index reads all seven literal fields in the observed profile
recipes and checks their environment, package selection and plain-space
separators. All three real profiles replay. Earlier findings and verdicts
remain archived.
[First review](../../evidence/P0-05-postgres-unresolved-owner-index/initial-review.json)
· [First test](../../evidence/P0-05-postgres-unresolved-owner-index/initial-test.json)
· [Second review](../../evidence/P0-05-postgres-unresolved-owner-index/second-review.json)
· [Second test](../../evidence/P0-05-postgres-unresolved-owner-index/second-test.json)
· [Third review](../../evidence/P0-05-postgres-unresolved-owner-index/third-review.json)
· [Third test](../../evidence/P0-05-postgres-unresolved-owner-index/third-test.json)
