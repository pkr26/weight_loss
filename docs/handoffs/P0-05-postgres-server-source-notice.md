# P0-05 PostgreSQL 17.6 source notice

Independent code review and testing were green on exact revision
`5bcc99720522025142ec79595724b2e77ce82c0c`. The offline report replayed
byte for byte. The tester passed all 62 controls, and the reviewer
passed 16 separate negative controls. Both authenticated the registered
owner link, pinned release checksum and retained notice files.
[Independent review](../../evidence/P0-05-postgres-server-source-notice/independent-review.json)
· [Independent test](../../evidence/P0-05-postgres-server-source-notice/independent-test.json)

The registered server derivation names the official PostgreSQL 17.6
source archive and matches its flat SHA-256. The report preserves six
stored ordered patches, the reconstruction of the generated locale
patch in sixth position, and the exact separate postPatch action. Both
notice files come from the verified source archive. Full linked-binary
reproducibility, extension licenses and release notice delivery remain
open.
[Source artifacts and replay](../../evidence/P0-05-postgres-server-source-notice/README.md)

The earlier tests found malformed archive ancestor and derivation
records, along with incomplete postPatch text and source links. The
final code rejects the malformed inputs and retains the action text.
[Initial review](../../evidence/P0-05-postgres-server-source-notice/initial-review.json)
· [Initial test](../../evidence/P0-05-postgres-server-source-notice/initial-test.json)
