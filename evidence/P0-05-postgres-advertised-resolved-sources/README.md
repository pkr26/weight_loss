# PostgreSQL advertised sources with direct dependencies resolved

The verifier added 126 authenticated direct recipes to the previous
5,964-recipe corpus. The 6,090 exact recipes cover the direct dependency
graph of all 41 active candidate owners. Their 39 declared source paths
and empty registered derivers are preserved.
[Complete report](verification.json)
· [Earlier candidate trace](../P0-05-postgres-advertised-source-coordinates/README.md)

Forty candidate owner associations have usable coordinates for 38
distinct fixed-source paths. Thirteen share identities with the earlier
reviewed coordinates. The 25 newly usable paths cover 27 associations
and comprise five flat archives and 20 recursive trees. The NSS
certificate data source is retained with `no_supported_fixed_hash`.
[Direct recipe evidence](../P0-05-postgres-advertised-dependency-bytes/README.md)

These coordinates describe the authenticated candidate recipes and their
input-addressed output declarations. Source byte verification, build
attribution and license notices remain open for the new candidates.
The report SHA-256 is
`d7f06a35daae4ea5520af2a25d3cf8da86e09bb4f1f8309f344aa179a02ce369`.

Replay offline with the retained PostgreSQL image and recipe evidence.

```sh
python3 -I -B -S evidence/P0-05-postgres-advertised-resolved-sources/verify.py \
  --image /path/to/postgres.tar
```
