# P0-05 PostgreSQL missing derivation cache lookup

Independent code review and testing were green on
`1d766defe8d7b0222e5959abb0ee7d4ef200960b`. Both reconciled all 114
recorded responses. The reviewer passed 26 negative controls. The tester
passed 123 controls and confirmed six recorded statuses with live
requests. An injected curl launch failure left all 114 lookups visible.
[Independent review](../../evidence/P0-05-postgres-missing-derivations/independent-review.json)
· [Independent test](../../evidence/P0-05-postgres-missing-derivations/independent-test.json)

The 72 active scanner owners link to 56 exact recipes absent from the
image. NixOS returned 25 descriptors covering 38 owners and 31 HTTP 404
responses. Supabase returned 56 HTTP 404 responses. Both positive
controls passed. The remaining 34 owners received 404s on both tested
caches. The receipt retains these misses and the 25 descriptors. The
follow-up verified the recipe bytes and signatures for all 25 hits.
[Survey and replay](../../evidence/P0-05-postgres-missing-derivations/README.md)
· [Verified cache recipes](P0-05-postgres-cached-recipes.md)

The first two revisions accepted malformed descriptor and framing
fields. The final tool checks complete bounded transfers, handles each
lookup failure independently and validates the requested store path, XZ
object hash and recognized descriptor fields. The earlier findings and
verdicts remain archived.
[Initial review](../../evidence/P0-05-postgres-missing-derivations/initial-review.json)
· [Initial test](../../evidence/P0-05-postgres-missing-derivations/initial-test.json)
· [Second review](../../evidence/P0-05-postgres-missing-derivations/second-review.json)
· [Second test](../../evidence/P0-05-postgres-missing-derivations/second-test.json)
