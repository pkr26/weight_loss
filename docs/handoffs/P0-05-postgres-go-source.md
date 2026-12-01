# P0-05 PostgreSQL gosu source attribution

Independent code review and testing were green on exact revision
`cb7dbab291aad97a7b5f01ae30f82f893cbdca59`. The offline report replayed
byte for byte. A separate ELF reader found the same three modules and
both embedded dependency checksums. The tester authenticated all
three source downloads from a new Go cache and passed all 40 controls.
The reviewer separately checked 21 controls.
[Independent review](../../evidence/P0-05-postgres-go-source/independent-review.json)
· [Independent test](../../evidence/P0-05-postgres-go-source/independent-test.json)

The exact ARM64 image layer and DiffID bind the sole regular gosu
executable. Its embedded main module names the clean revision used
by tag `1.19`. The two embedded dependency checksums match the
retained Go source archives and gosu go.sum. All four source license
and patent files were retained. The image executable was read as data.
Historical linked-binary reproducibility, separate publisher signatures,
and full image licensing remain open.
[Artifacts and replay](../../evidence/P0-05-postgres-go-source/README.md)

The first checks found insufficient binding to the checksum download
receipt and incomplete rejection of entries below the executable.
The final revision checks the full module origin and rejects every
descendant before considering whiteouts.
[Initial review](../../evidence/P0-05-postgres-go-source/initial-review.json)
· [Initial test](../../evidence/P0-05-postgres-go-source/initial-test.json)
· [Second test](../../evidence/P0-05-postgres-go-source/second-test.json)
