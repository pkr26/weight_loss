# P0-05 PostgreSQL refreshed owner output index

The locked PostgreSQL arm64 image and authenticated cache receipts yielded
6,091 parsed recipes and 8,023 output declarations. The index covers all
178 historically unresolved owners. It retains every original declaration
and registry identity. All 34 missing registered derivations remain absent.
[Full observation](../../evidence/P0-05-postgres-refreshed-owner-index/verification.json)

The refreshed registry-path comparison has 96 unique candidate matches, one
ambiguous Keyutils path and 81 unmatched paths. Seventeen unmatched owners
are active and 64 are inactive. Forty-one previously unmatched owners have
existing verified notice links. Four more have declarations from authenticated
dependency recipes for libxml2, zstd, publicsuffix-list and Keyutils. Their
source traces are still open. Installed build provenance and patch and linked
dependency licensing remain open. [Prior observation](P0-05-postgres-unresolved-owner-index.md) ·
[Notice source coverage](P0-05-postgres-candidate-notice-coverage.md)

The first revision admitted inconsistent source details in negative controls.
The corrected join replays all five archived notice receipts, checks exact
serialized output, and binds each verified notice source to the declared
identity or the separately signed NSS upstream output. It also checks the
registry NAR hash and ARM64 declaration.
[Initial review](../../evidence/P0-05-postgres-refreshed-owner-index/initial-review.json) ·
[Initial test](../../evidence/P0-05-postgres-refreshed-owner-index/initial-test.json)

Independent review and testing were green on
`c684535c4155c839be1bb91a609049e8f3fe1f7f`. Both reproduced the report byte
for byte. Their separate recipe recounts matched the full corpus and all
178 owner rows. Independent testing passed 53 focused checks.
[Final review](../../evidence/P0-05-postgres-refreshed-owner-index/independent-review.json) ·
[Final test](../../evidence/P0-05-postgres-refreshed-owner-index/independent-test.json)
