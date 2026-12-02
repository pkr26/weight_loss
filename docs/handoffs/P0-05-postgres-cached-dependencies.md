# P0-05 PostgreSQL cached direct dependency verification

Independent code review and testing were green on
`c530c2026652bc1202719e2c25b7eb87e426b2b7`. Both reproduced the
verification report byte for byte. The reviewer passed 21 negative
controls. The tester passed 62 verifier controls and checked all 52
Ed25519 signatures and 260 changed signature or message cases with
independent arithmetic.
[Independent review](../../evidence/P0-05-postgres-cached-dependencies/independent-review.json)
· [Independent test](../../evidence/P0-05-postgres-cached-dependencies/independent-test.json)

All 52 exact NixOS object requests returned HTTP 200. The compressed
bytes, signed NARs and text content addresses match the exact store
paths. All 52 Linux ARM64 recipes reproduce their signed reference sets.
The follow-up uses these direct recipes to resolve the owner source
coordinates. Source and distribution notice verification remain open.
[Verification and replay](../../evidence/P0-05-postgres-cached-dependencies/README.md)
· [Direct dependency survey](P0-05-postgres-missing-dependencies.md)
· [Resolved source coordinates](P0-05-postgres-resolved-cache-sources.md)

The first revision accepted malformed builder paths and unsupported or
empty recipe outputs. The final reader checks canonical builder paths,
output names and paths, and supported hash fields. The earlier verdicts
remain archived.
[Initial review](../../evidence/P0-05-postgres-cached-dependencies/initial-review.json)
· [Initial test](../../evidence/P0-05-postgres-cached-dependencies/initial-test.json)
