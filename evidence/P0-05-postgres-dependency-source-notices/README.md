# PostgreSQL dependency source notices

The verifier links three authenticated child source outputs to five
notices already present in reviewed artifacts. It checks the NAR path,
hash and size for the libxml2 and zstd trees. For Keyutils it hashes the
original 137,022-byte release archive, reconstructs the 137,136-byte
regular-file NAR and checks both original license files against the
reviewed notice collection. [Report](verification.json) ·
[Child recipe evidence](../P0-05-postgres-dependency-source-recipes/README.md)

The report preserves distinct earlier and current source recipes. All
three candidate owners still have empty registered derivers. Installed
build, patch and linked notice attribution remain open. The separately
verified Public Suffix List completes the source notice scope for the
fourth child. [Public Suffix List](../P0-05-postgres-public-suffix-source-notice/README.md)

Set `keyutils_archive` to the retained Keyutils 1.6.3 gzip archive
with SHA-256 `a61d5706136ae4c05bd48f86186bcfdbd88dd8bd5107e3e195c924cfc1b39bb4`.
Use a direct file path through real directories. Run this command from
the repository root to reproduce the report with the local notice
artifacts.

```sh
python3 -I -B -S evidence/P0-05-postgres-dependency-source-notices/verify.py \
  --keyutils-archive "$keyutils_archive"
```
