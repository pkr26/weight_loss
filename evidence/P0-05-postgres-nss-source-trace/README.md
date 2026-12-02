# PostgreSQL NSS certificate source candidate trace

The authenticated NSS certificate candidate recipe declares four
input-addressed outputs. Its `out` declaration matches the active
image path, whose original registry has an empty derivation field.
The candidate selects `out` from the authenticated certificate
extraction recipe. That recipe names the source path, selects `out`
from the source recipe and copies `lib/ckfw/builtins/certdata.txt`.
[Candidate graph](../P0-05-postgres-advertised-resolved-sources/README.md)

The source recipe and source path were absent from the original image.
The source recipe was also absent from the verified cached recipe
cohorts. NixOS returned HTTP 200 with the exact source recipe and
recursive output descriptors. Supabase returned HTTP 404 for both.
Both positive controls passed. Source hashes and signatures from these
published descriptors still require authentication.
[Trace and six raw responses](observations.json)

The extraction recipe selects `0vwj6hn3qwa12bf0is45n60dr46rqmz7-source.drv`.
The published output descriptor advertises
`72pyn8synfqc7rk1hvpygwk4fdc691ab-source.drv`. The receipt keeps both
recipe identities and the original empty registered deriver.

The report SHA-256 is
`4e82ad29cc85333df6c56e93d5ddd4bc11026c8db55e9ec08fc657eff5e5bd3a`.
Replay uses the locked PostgreSQL image and authenticated recipe
archives, then queries the same six public descriptor paths.

```sh
python3 -I -B -S evidence/P0-05-postgres-nss-source-trace/discover.py \
  --image /path/to/postgres.tar
```
