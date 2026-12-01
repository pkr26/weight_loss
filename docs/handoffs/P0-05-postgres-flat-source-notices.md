# P0-05 PostgreSQL flat-source notices

Independent code review and testing were green on exact revision
`6cc5af851070dd8a4b974c3564810fc846b3d0f0`. Both replay outputs matched
byte for byte. The tester passed 109 controls and independently matched
23 archive digests and sizes, 28 distinct Nix owners and all 42 notice
files. The reviewer passed 33 negative controls.
[Independent review](../../evidence/P0-05-postgres-flat-source-notices/independent-review.json)
· [Independent test](../../evidence/P0-05-postgres-flat-source-notices/independent-test.json)

Twenty-two public source downloads and the previously verified
PostgreSQL release archive matched their locked flat hashes. The
archive preserves 38 root files and four ACL and Attr files in their
direct documentation directories. A separate replay verifies all 28
recursive sources. Complete patched-package license attribution and
distribution notices remain open.
[Source notice artifacts](../../evidence/P0-05-postgres-flat-source-notices/README.md)
· [Recursive source notices](P0-05-postgres-recursive-source-notices.md)

The earlier verifiers accepted malformed stream endings, incompatible
archive paths and repeated owner identities. The final replay checks
each compressed stream to completion, validates tar end records,
rejects colliding or nonportable notice paths and keeps owners distinct.
[Initial review](../../evidence/P0-05-postgres-flat-source-notices/initial-review.json)
· [Initial test](../../evidence/P0-05-postgres-flat-source-notices/initial-test.json)
· [Second review](../../evidence/P0-05-postgres-flat-source-notices/second-review.json)
· [Second test](../../evidence/P0-05-postgres-flat-source-notices/second-test.json)
