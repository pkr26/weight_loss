# P0-05 PostgreSQL cached derivation verification

Independent code review and testing were green on
`7239b7cd20e1fd0354765fd61525506510a2c445`. Both reproduced the
verification report byte for byte. The reviewer passed 28 controls. The
tester passed 113 verifier controls and checked 25 signatures and 125
signature changes using independent Ed25519 arithmetic.
[Independent review](../../evidence/P0-05-postgres-cached-recipes/independent-review.json)
· [Independent test](../../evidence/P0-05-postgres-cached-recipes/independent-test.json)

All 25 NixOS cache downloads returned HTTP 200. The compressed and NAR
hashes, extents, text content addresses, store paths and input references
matched. The 25 Linux ARM64 recipes contain the named outputs associated
with all 38 scanner owners. The follow-up identifies their 52 missing
direct dependencies and one partial util-linux source candidate. Source
licenses remain open. The survey retains another 31 recipes covering
34 owners that returned 404 on both caches.
[Verification and replay](../../evidence/P0-05-postgres-cached-recipes/README.md)
· [Original survey](P0-05-postgres-missing-derivations.md)
· [Recovered source coordinates](P0-05-postgres-cached-source-coordinates.md)

The final verifier pins and snapshots its CryptoKit source, stages its
receipt before publication and keeps valid outcomes available when a
known recipe has malformed transfer evidence. It rejects ambiguous JSON
fields and out-of-range numbers. Earlier findings and verdicts remain
archived.
[Initial review](../../evidence/P0-05-postgres-cached-recipes/initial-review.json)
· [Initial test](../../evidence/P0-05-postgres-cached-recipes/initial-test.json)
· [Second review](../../evidence/P0-05-postgres-cached-recipes/second-review.json)
· [Second test](../../evidence/P0-05-postgres-cached-recipes/second-test.json)
· [Third review](../../evidence/P0-05-postgres-cached-recipes/third-review.json)
· [Third test](../../evidence/P0-05-postgres-cached-recipes/third-test.json)
