# PostgreSQL advertised direct dependency cache lookup

On December 1, 2026, the lookup queried each of the 126 missing direct
recipe paths at both public caches. The paths have 243 associations
across the 41 active candidate owners. Both positive controls returned
HTTP 200 and matched their expected paths.
[Complete lookup receipts](observations.json.gz)
· [Source coordinate scope](../P0-05-postgres-advertised-source-coordinates/README.md)

| Cache | Exact direct recipe descriptor | HTTP 404 |
| --- | ---: | ---: |
| NixOS | 126 | 0 |
| Supabase PostgreSQL | 0 | 126 |

Each NixOS response reports a text content address. The 254 retained
receipts include raw response bodies, verified transport classification
and the original scope. The uncompressed report SHA-256 is
`957a5fb4753dc38fbd92cea08ba7b94dfc8c7c6dfb45e14c7f6de3909cf438dd`.

Replay contacts the same two caches for descriptor requests only. The
published recipe claims require signature and object validation before
they can contribute source coordinates or notices.

```sh
python3 -I -B -S evidence/P0-05-postgres-advertised-dependency-cache/discover.py
```
