# P0-05 PostgreSQL libxml2 source origin exception

Independent code review and testing were green on
`6aa334da8b3e79b7e781f65c69f4a1ed71ae8970`. Both reproduced the report
and exact copyright file byte for byte. The tester passed 66 controls
and independently checked the cache signatures, three owner bindings
and the canonical source tree.
[Independent review](../../evidence/P0-05-postgres-libxml2-source-exception/independent-review.json)
· [Independent test](../../evidence/P0-05-postgres-libxml2-source-exception/independent-test.json)

The exact declared tag query returned HTTP 200 after one same-host
redirect. The root-stripped GitLab archive matched the locked recursive
digest and the 20,824,848-byte NAR in the signed public NixOS descriptor.
The source tree contains the retained 1,314-byte `Copyright`. The
descriptor identifies its distinct cache recipe. The report preserves
both recipe identities and identifies the fields covered by the
signature. This evidence resolves the three libxml2 source associations.
[Verification and replay](../../evidence/P0-05-postgres-libxml2-source-exception/README.md)

The first revision admitted a different syntactically valid cache
derivation in a modified descriptor. The final revision preserves the
exact observed identity and the original coordinate classification.
Earlier verdicts remain archived.
[Initial review](../../evidence/P0-05-postgres-libxml2-source-exception/initial-review.json)
· [Initial test](../../evidence/P0-05-postgres-libxml2-source-exception/initial-test.json)
