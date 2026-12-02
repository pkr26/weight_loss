# PostgreSQL advertised recipe cache lookup

On December 1, 2026, both public caches received a query for each of
the 61 published recipe hints. The hints cover 62 exact store paths and
retain all 65 origin and owner observations. Both positive controls
returned HTTP 200 with their expected descriptors.
[Complete receipts](observations.json.gz)
· [Output fingerprint evidence](../P0-05-postgres-output-cache-signatures/README.md)

| Cache | Exact recipe path descriptor | HTTP 404 |
| --- | ---: | ---: |
| NixOS | 40 | 21 |
| Supabase PostgreSQL | 0 | 61 |

The 40 NixOS descriptors cover recipe hints for 41 store paths and
report text content addresses. Both caches missed the other 21 recipe
paths. All 124 responses are preserved. The report's uncompressed
SHA-256 is
`71284ca575753ae80252c46b5525958b678ab0b0a03e3eee099af392dd530b53`.

The lookup uses the reviewed request and response reader. It binds the
primary cache signers and both expected positive control paths to the
fingerprint report. Cache claims, recipe bytes, their output declarations
and source provenance require further validation. A replay issues only
descriptor requests and records the actual current responses and timestamps.

```sh
python3 -I -B -S evidence/P0-05-postgres-advertised-recipe-cache/discover.py
```
