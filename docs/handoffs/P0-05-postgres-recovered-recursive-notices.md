# P0-05 PostgreSQL notices from recovered recursive sources

Independent code review and testing were green on
`f3a317a8a7a305aa3863c9b7eb715d4cafdf8541`. Both reproduced the report
and notice archive byte for byte. The reviewer rejected 13 modified
recipe controls. The tester passed 83 controls and independently checked
the authenticated inputs, four canonical trees and six notices.
[Independent review](../../evidence/P0-05-postgres-recovered-recursive-notices/independent-review.json)
· [Independent test](../../evidence/P0-05-postgres-recovered-recursive-notices/independent-test.json)

All four GitHub requests returned HTTP 200, and the root-stripped
release trees matched their locked recursive hashes. The notice archive
preserves six files for libcap-ng, Public Suffix List, Brotli and Zstd
across six package owners. Separate evidence verifies the exact libxml2
archive and notice. Complete patched-package and distribution notices
remain open.
[Verification and replay](../../evidence/P0-05-postgres-recovered-recursive-notices/README.md)
· [Libxml2 origin exception](P0-05-postgres-libxml2-source-exception.md)

The earlier checks identified unsupported unpack hooks and changes to
the outer recipe environment and builder arguments that could pass the
parser. The final revision binds the exact invocation and both layers
of environment data. The earlier verdicts remain archived.
[First review](../../evidence/P0-05-postgres-recovered-recursive-notices/initial-review.json)
· [First test](../../evidence/P0-05-postgres-recovered-recursive-notices/initial-test.json)
· [Second review](../../evidence/P0-05-postgres-recovered-recursive-notices/second-review.json)
· [Second test](../../evidence/P0-05-postgres-recovered-recursive-notices/second-test.json)
