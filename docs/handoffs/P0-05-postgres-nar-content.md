# P0-05 PostgreSQL Nix content hashes

Independent code review and testing were green on exact revision
`6119cba2aff5cbb05c7e2a7c9fb3b49583fd58a3`. Both replays produced
the same full report. The tester separately checked all 29 compressed
layer digests and independently serialized five representative NARs,
including both changed outputs. All 38 test controls passed.
[Independent review](../../evidence/P0-05-postgres-nar-content/independent-review.json)
· [Independent test](../../evidence/P0-05-postgres-nar-content/independent-test.json)

All 830 registered non-derivation store paths matched the initial Nix
layer. In the final image, 828 paths matched, including 243 of 245
active profile paths and 150 of 151 paths with previously verified
cache metadata signatures. Layer 9 added the PostgreSQL timezonesets
symlink. Layer 29 added the pgsodium getkey symlink to the combined
output. The hashes record literal symlink targets. The results retain
both differences and the original 5,847 out-of-scope derivation files.
[Results and replay](../../evidence/P0-05-postgres-nar-content/README.md)

The initial checks found missing OCI export index validation and
acceptance of empty and NUL-containing archive symlink targets. The
final code verifies the selected descriptor and rejects those fixtures.
Complete license attribution, delivered notices and publisher
authentication remain open.
[Retained image notices](P0-05-postgres-shipped-notices.md)
[Initial review](../../evidence/P0-05-postgres-nar-content/initial-review.json)
· [Initial test](../../evidence/P0-05-postgres-nar-content/initial-test.json)
