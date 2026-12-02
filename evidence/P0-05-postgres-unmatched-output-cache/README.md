# PostgreSQL unmatched output cache lookup

On December 1, 2026, the lookup queried 126 exact image store paths
on each of two caches. Both positive controls returned HTTP 200 with
their expected path. All 254 complete response bodies are retained.
[Lookup evidence](observations.json.gz)
· [Reviewed scope](../P0-05-postgres-unresolved-owner-index/README.md)

| Cache | Exact path, NAR hash and size match | HTTP 404 |
| --- | ---: | ---: |
| NixOS | 125 | 1 |
| Supabase PostgreSQL | 3 | 123 |

The 128 matching descriptors cover 125 distinct paths, including all
62 active unmatched owners. The three Supabase paths also match on
NixOS. Both caches returned HTTP 404 for the inactive
`8whvf7xqdswq3yq0f6sgmwrdkyv7vrvm-pgrouting-3.4.1-pg17.patch`.
Sixty-five descriptors covering 62 paths advertise 61 distinct recipes.
The three jointly published paths advertise the same recipes at both
caches. Signature and recipe validation remain open for this scope.

The program accepts the observed `xz` and `zstd` output descriptor
formats, including the four NixOS legacy `binary/octet-stream` responses.
It retains optional reference fields, reported signatures and advertised
recipe identities. The object URL may use the compressed file hash or
the NAR hash. It checks each reported recursive fixed content address
against the NAR hash and empty reference set. The lookup downloads
descriptor bodies only. The matching classification compares the
reported path, NAR hash and size to the reviewed registry. It contributes
no new attribution or notice claims.

The uncompressed report SHA-256 is
`524d146bd53e8cbff284ed5c4159c1ad776e4dd1c2839300ce952ceadd10e5c9`.
The lookup used macOS Python 3.9.6 and curl 8.7.1. A replay contacts the
same public caches and records current results and UTC timestamps.

```sh
python3 -I -B -S evidence/P0-05-postgres-unmatched-output-cache/discover.py
```
