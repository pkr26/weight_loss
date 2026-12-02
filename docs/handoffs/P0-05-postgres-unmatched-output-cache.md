# P0-05 PostgreSQL unmatched output cache lookup

Independent code review and testing were green on
`9c10db7d6612da9b5fb9f0319c06adfad34490bb`. Both reproduced all 254
archived responses and their classifications byte for byte. The
independent tester passed 100 controls, including complete HTTP errors,
process failures, malformed descriptors and contradictory receipts.
[Independent review](../../evidence/P0-05-postgres-unmatched-output-cache/independent-review.json)
· [Independent test](../../evidence/P0-05-postgres-unmatched-output-cache/independent-test.json)

NixOS published matching descriptors for 125 of the 126 exact store
paths. Supabase published three of the same paths. The published
descriptors match the registered path, NAR hash and size for all 62
active owners. Both caches missed the inactive pgRouting patch. The
receipts preserve 65 reported derivation fields covering 61 distinct
recipe paths. Cache signatures, recipes and additional license
attribution remain open for this scope.
[Lookup evidence](../../evidence/P0-05-postgres-unmatched-output-cache/README.md)

The final verifier checks the receipt schema, recomputes HTTP and body
classification for all states, and validates supported recursive fixed
content addresses and owner identities from both input inventories.
The earlier findings and verdicts remain archived.
[First review](../../evidence/P0-05-postgres-unmatched-output-cache/initial-review.json)
· [First test](../../evidence/P0-05-postgres-unmatched-output-cache/initial-test.json)
· [Second review](../../evidence/P0-05-postgres-unmatched-output-cache/second-review.json)
· [Second test](../../evidence/P0-05-postgres-unmatched-output-cache/second-test.json)
