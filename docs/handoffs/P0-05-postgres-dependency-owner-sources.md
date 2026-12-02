# P0-05 PostgreSQL dependency owner source trace

Four active scanner owners for libxml2, zstd, publicsuffix-list and
Keyutils have candidate output declarations in authenticated ARM64
dependency recipes. The trace binds each declaration to the unchanged
image registry row, an explicit `src` path and a signed recipe reference
with the `out` label. All four input recipes were absent from the locked
image and the earlier authenticated recipe cohorts.
[Refreshed owner index](P0-05-postgres-refreshed-owner-index.md)

Both cache controls returned usable descriptors. NixOS returned HTTP 200
for four input recipes and four output paths. The output descriptors
include three recursive source trees and the Keyutils flat archive.
Supabase returned HTTP 404 for all eight target paths. The trace preserves
the raw responses and the three advertised recursive deriver hints. The
candidate child recipe signatures, bytes and exact output bindings still
need verification. [Survey and replay](../../evidence/P0-05-postgres-dependency-owner-sources/README.md)

The first version accepted a flat digest that produced a different store
path and treated ordinary cache responses as text recipe descriptors.
The corrected trace computes canonical flat and recursive paths and keeps
ordinary xz and zstd recipe responses unrecognized. Offline replay keeps
all 18 archived responses byte for byte.
[Nix store path specification](https://nix.dev/manual/nix/2.32/protocols/store-path)

Independent code review and testing were green on
`83fd815da92aa6df83b8bafe5247ff1acc1cb6e2`. They confirmed the four
source declarations and all recorded HTTP responses on the same revision.
The tester passed 60 focused checks, including both-origin classification
and explicit nonresponses. Earlier verdicts remain archived.
[Final review](../../evidence/P0-05-postgres-dependency-owner-sources/independent-review.json) ·
[Final test](../../evidence/P0-05-postgres-dependency-owner-sources/independent-test.json) ·
[Initial review](../../evidence/P0-05-postgres-dependency-owner-sources/initial-review.json) ·
[Initial test](../../evidence/P0-05-postgres-dependency-owner-sources/initial-test.json) ·
[Intermediate review](../../evidence/P0-05-postgres-dependency-owner-sources/second-review.json) ·
[Follow-up review finding](../../evidence/P0-05-postgres-dependency-owner-sources/second-review-supplement.json) ·
[Intermediate test](../../evidence/P0-05-postgres-dependency-owner-sources/second-test.json)
