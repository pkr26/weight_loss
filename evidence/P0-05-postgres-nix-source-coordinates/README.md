# PostgreSQL Nix source coordinates

The offline replay checks all 274 original Nix scanner rows against the
6,677 actual registry entries and all 5,847 `.drv` paths in the pinned
image. It retains each owner, original scanner license field, active
profile state and the observed source status.
[Complete report](verification.json.gz)
· [Image registry and provenance](../P0-05-postgres-nix-closure/README.md)

| Source status | All Nix rows | Active profile rows |
| --- | ---: | ---: |
| Fixed source coordinates recorded | 56 | 56 |
| Retained derivation has no declared source | 2 | 2 |
| Registered derivation absent | 72 | 72 |
| No registered derivation | 144 | 80 |

The 56 matching rows resolve to 51 distinct fixed source derivations.
Twenty-three declare flat file hashes and 28 declare recursive output
hashes. Recursive hashes apply to the output tree after the recorded
recipe operations. The report records the original origin, hash,
revision and post-fetch action digest where present. All 51 exact
source output paths are absent from the Nix copy layer.
Source content and license interpretation continue to require their own
evidence. [Nix derivation semantics](https://nix.dev/manual/nix/2.34/store/derivation/outputs/content-address)

Replay from the repository root with the exact retained image archive.
The tool reads the locked archive, verifies the SQLite copy, and treats
each derivation as data.
[Image archive digest](../P0-05-supabase-image-license-inventory/archive-evidence.json)

```sh
(
  set -eu
  : "${postgres_archive:?Set the locked PostgreSQL archive path}"
  pg_nix_evidence=evidence/P0-05-postgres-nix-source-coordinates
  pg_nix_replay=$(mktemp -d)
  python3 -I -B -S "$pg_nix_evidence/verify.py" --archive "$postgres_archive" > "$pg_nix_replay/report.json"
  gzip -dc "$pg_nix_evidence/verification.json.gz" > "$pg_nix_replay/expected.json"
  cmp "$pg_nix_replay/report.json" "$pg_nix_replay/expected.json"
)
```
