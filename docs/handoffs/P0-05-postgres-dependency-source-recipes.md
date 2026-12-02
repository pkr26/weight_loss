# P0-05 PostgreSQL dependency source recipes

The replay verifies eight Ed25519 signatures using the pinned NixOS key.
Four bind the child recipe descriptors, and four bind the corresponding
published fixed-source fingerprints. All four recipe downloads returned
HTTP 200. Each decoded XZ body matched the exact compressed object,
uncompressed NAR, recipe text identity and signed reference list. The
child `out` label matches the source path declared by the authenticated
parent recipe. [Full report](../../evidence/P0-05-postgres-dependency-source-recipes/verification.json) ·
[Raw downloads](../../evidence/P0-05-postgres-dependency-source-recipes/downloads.json)

The libxml2, zstd and publicsuffix-list child recipes declare recursive
sources. The generic reader could not resolve the libxml2 recipe's origin.
An earlier bounded check verified the same source tree. The publicsuffix-list
recipe pins commit `1ef6d3bc102c85d12e92be54ec0dad8ee990dd5f`. Keyutils declares a flat
archive with separate flat and NAR SHA-256 values. The original registry
derivers remain empty. The report records published deriver hints
separately from signature fields. Follow-up components bind the four
exact outputs to reviewed source bytes and notices.
[Candidate trace](P0-05-postgres-dependency-owner-sources.md) ·
[Libxml2, zstd and Keyutils notices](P0-05-postgres-dependency-source-notices.md) ·
[Public Suffix List notice](P0-05-postgres-public-suffix-source-notice.md)

The first revision accepted a bare SHA-256 content address and
contradictory fixed-output metadata in direct negative controls. The
revised verifier requires the fixed-address prefix and checks agreement
between the recipe's declared output, its hash attributes and the signed
source identity. The genuine receipt replays byte for byte.
[Initial code review](../../evidence/P0-05-postgres-dependency-source-recipes/initial-review.json) ·
[Initial test](../../evidence/P0-05-postgres-dependency-source-recipes/initial-test.json)

Independent code review and testing were green on
`b3ce4871f7334a8563e461a8c2a33afdb0e89f4c`. Both verified the four
objects and eight signatures. Independent testing passed 65 focused
checks and 40 signature mutation controls. A mixed transport failure
replay retained three verified siblings and the one unconfirmed result.
[Final review](../../evidence/P0-05-postgres-dependency-source-recipes/independent-review.json) ·
[Final test](../../evidence/P0-05-postgres-dependency-source-recipes/independent-test.json)
