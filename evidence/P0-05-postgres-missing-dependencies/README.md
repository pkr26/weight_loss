# PostgreSQL direct dependency cache lookup

The recovered recipe report identifies 52 exact direct dependencies
absent from both verified recipe inventories. The NixOS cache returned
a matching descriptor for all 52 paths. The Supabase PostgreSQL cache
returned HTTP 404 for all 52. Both known positive controls returned
HTTP 200 with their expected descriptor.
[Lookup evidence](observations.json.gz)
· [Recovered recipe scope](../P0-05-postgres-cached-source-coordinates/README.md)

The retained receipt records all 106 requests, selected response
headers, raw bytes and hashes. Its uncompressed SHA-256 is
`a12d1eb9f6b00760ed2e366bbf41c3560ac0e521e853750ef46d1bed0abbbe0a`.
Recipe authentication and source attribution remain pending for these
52 matching descriptors.

Replay with system curl 8.4.0 or newer and an active network connection.
The live reader records the UTC lookup timestamps and current outcomes.

```sh
python3 -I -B -S evidence/P0-05-postgres-missing-dependencies/discover.py
```
