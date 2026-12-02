# P0-05 PostgreSQL direct dependency cache lookup

Independent code review and testing were green on
`85715880a94a66eb599766f278ef6f375177bd4d`. The reviewer passed 12
negative controls. The tester passed 27 controls, reconciled all 106
response bodies and repeated six recorded lookups. All 52 Supabase 404
bodies identify the exact requested object key.
[Independent review](../../evidence/P0-05-postgres-missing-dependencies/independent-review.json)
· [Independent test](../../evidence/P0-05-postgres-missing-dependencies/independent-test.json)

NixOS returned matching descriptors for all 52 direct dependencies in
the recovered recipe report. Supabase returned HTTP 404 for all 52.
Each positive control passed. The receipts preserve the original HTTP
responses. The follow-up verifies the signatures and bytes for all 52
objects. Source attribution remains open.
[Lookup evidence](../../evidence/P0-05-postgres-missing-dependencies/README.md)
· [Original dependency scope](P0-05-postgres-cached-source-coordinates.md)
· [Verified dependency recipes](P0-05-postgres-cached-dependencies.md)
