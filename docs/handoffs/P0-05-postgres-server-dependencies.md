# P0-05 PostgreSQL server dependency evidence

The PostgreSQL 17.6 cache archive matches its pinned compressed and expanded
digests. Its `bin/postgres` matches the exact Linux ARM64 executable previously
captured from the locked Supabase image. The larger final image Nix tree has a
different digest. This byte comparison applies to the executable.
[Dependency receipt](../../evidence/P0-05-postgres-server-dependencies/dependencies.json)
· [Prior image ownership](P0-05-postgres-binary-ownership.md)

Static inspection found 13 direct dependency names, nine ordered search roots
and the AArch64 interpreter. Each search root matches a stored owner in the
reviewed image inventory. ICU has a verified notice in the image. Six owners
have source notice evidence for their exact versions and selected store paths.
The exact LZ4 and Linux-PAM store owners lack verified notice links. The
PostgreSQL server's original source and license notice remain bound to the
same executable. [Primary source notice](P0-05-postgres-server-source-notice.md)

This check ran on Command Line Tools with static ELF inspection. The existing
synthetic smoke result supplies runtime evidence for the pinned image. Actual
loader resolution, all transitive and runtime-loaded dependencies, and the
remaining development-image license triage remain open. BACKEND owns the pin
and compatibility check. SECURITY owns review of any changed notice or source
obligations. There is no schema or deployment change.
[Synthetic compatibility](P0-05-supabase-image-compatibility.md)

Separate code review and testing were green on `1afcb47`. Both independently
verified the signed archive and parsed the ELF without executing it. The tester
rejected eight altered inputs and confirmed the two open notice links.
[Code review](../../evidence/P0-05-postgres-server-dependencies/independent-review.json)
· [Independent test](../../evidence/P0-05-postgres-server-dependencies/independent-test.json)
