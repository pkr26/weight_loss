# P0-05 PostgreSQL dependency source notices

Three authenticated child source paths now bind to five reviewed notice
files. Libxml2 matches the prior 20,824,848-byte NAR and its exact
`Copyright`. Zstd matches the prior 8,501,088-byte NAR and its
`COPYING` and `LICENSE`. Both links preserve the separate earlier and
current recipe identities. [Verification report](../../evidence/P0-05-postgres-dependency-source-notices/verification.json) ·
[Authenticated children](P0-05-postgres-dependency-source-recipes.md)

The original Keyutils release archive is 137,022 flat bytes. Encoding it
as a regular-file NAR gives 137,136 bytes and the signed NAR SHA-256. Both
license files match the bytes in the original release and reviewed
notice collection. The Public Suffix List component covers the fourth
child. Original empty registry derivers are preserved. Installed build,
patch and linked notice attribution remain open.
[Independent source reconstruction](../../evidence/P0-05-postgres-dependency-source-notices/independent-source-identity.json) ·
[Public Suffix List](P0-05-postgres-public-suffix-source-notice.md)

Initial testing reproduced two ways to supply genuine input bytes
through symlinked parents. The final verifier opens real directories and
the regular leaf through the opened directory descriptors. Independent
code review and testing were green on
`9ff54fb3be546ac672dec62cb6076a8d31a0252d`. Testing passed 12 positive
checks and 39 negative controls.
[Final review](../../evidence/P0-05-postgres-dependency-source-notices/independent-review.json) ·
[Final test](../../evidence/P0-05-postgres-dependency-source-notices/independent-test.json) ·
[Initial review](../../evidence/P0-05-postgres-dependency-source-notices/initial-review.json) ·
[Initial test](../../evidence/P0-05-postgres-dependency-source-notices/initial-test.json)
