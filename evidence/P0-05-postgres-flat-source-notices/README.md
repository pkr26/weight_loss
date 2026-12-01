# PostgreSQL flat-source notice evidence

All 23 selected source archives match the locked flat SHA-256 values
and cover 28 original Nix owner rows. The acquisition record contains
22 successful public downloads and the official PostgreSQL source
archive verified in the earlier notice component.
[Download observations](download-attempts.json)
· [Source binding](../P0-05-postgres-nix-source-coordinates/README.md)
· [PostgreSQL official source evidence](../P0-05-postgres-server-source-notice/README.md)

The notice archive preserves 42 original files across all 23 sources,
including the ACL and Attr notices under their `doc` directories. The
manifest records each
archive digest, owner rows and original notice path, size and digest.
Unobserved, nonregular and unusable candidates stay visible. Patch
licensing, recursive sources, transitive dependency terms and release
notice delivery still require their own coverage.
[Manifest](verification.json) · [Source notices](source-notices.tar.gz)

## Replay

Use the owned directory containing the 23 retained archives. Each
filename is its 64-character SHA-256 with no suffix. The acquisition
record gives the original public URLs. The replay matches the checksum
and uses a new output path for the notice archive.

```sh
(
  set -eu
  : "${postgres_source_cache:?Set the retained source archive directory}"
  pg_flat_evidence=evidence/P0-05-postgres-flat-source-notices
  pg_flat_replay=$(mktemp -d)
  python3 -I -B -S "$pg_flat_evidence/verify.py" --archives "$postgres_source_cache" \
    --notices "$pg_flat_replay/source-notices.tar.gz" > "$pg_flat_replay/verification.json"
  cmp "$pg_flat_replay/verification.json" "$pg_flat_evidence/verification.json"
  cmp "$pg_flat_replay/source-notices.tar.gz" "$pg_flat_evidence/source-notices.tar.gz"
)
```
