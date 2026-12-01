# P0-05 PostgreSQL image notice files

Independent code review and testing were green on exact revision
`7e2cb78aef0a52b7a132cad19236a4ac39d7462d`. Both replays produced the
archive and manifest byte for byte. The tester independently checked
all 13 image members and seven package bindings. The reviewer passed
16 negative controls. Independent testing passed all 34 controls.
[Independent review](../../evidence/P0-05-postgres-shipped-notices/independent-review.json)
· [Independent test](../../evidence/P0-05-postgres-shipped-notices/independent-test.json)

The artifact preserves the observed notice files from GDAL, Supabase
Groonga, ICU 75.1 and 76.1, flex, PROJ and Bison. The manifest ties each
file to the original path, size, digest, package row and matching final
Nix output. Groonga's bundled subcomponent notices retain their original
paths. The other 267 Nix scanner rows, full license attribution and
distribution notices remain open.
[Artifacts and replay](../../evidence/P0-05-postgres-shipped-notices/README.md)
