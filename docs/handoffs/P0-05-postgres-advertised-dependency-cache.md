# P0-05 PostgreSQL advertised direct dependency cache lookup

Independent code review and testing approved
`ecb6d3ae99ccdcf620d35ed39cc375b5a6576328`. Both reproduced the
archived report. The tester passed 41 controls and checked all 254
requests, including the exact object key for each Supabase miss.
[Independent review](../../evidence/P0-05-postgres-advertised-dependency-cache/independent-review.json)
· [Independent test](../../evidence/P0-05-postgres-advertised-dependency-cache/independent-test.json)

NixOS returned text-address descriptors for all 126 direct paths.
Supabase returned HTTP 404 for those same paths. Both positive
controls passed. The scope retains all 243 associations with 41 active
owners and keeps the published metadata distinct from recipe signature
and byte verification.
[Lookup report and replay](../../evidence/P0-05-postgres-advertised-dependency-cache/README.md)

The final verifier checks the exact association count and requires
owners sharing a recipe to have the same missing dependency set.
Earlier verdicts and findings remain archived.
[Initial review](../../evidence/P0-05-postgres-advertised-dependency-cache/initial-review.json)
· [Initial test](../../evidence/P0-05-postgres-advertised-dependency-cache/initial-test.json)
