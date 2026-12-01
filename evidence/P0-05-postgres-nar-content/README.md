# PostgreSQL Nix content replay

The locked ARM64 archive contains 830 registered non-derivation store
paths, including the 245 active profile paths. The initial image layer
matches the registered NAR hash and size of every one. The final image
still matches 828 paths, including 243 active paths. Of 151 store paths
with previously verified cache signatures over their registered metadata,
150 still match the registered final hash and size.
[Prior metadata and signature review](../P0-05-postgres-nix-closure/README.md)
· [Complete per-path result](verification.json.gz)

Layer 9 adds the PostgreSQL timezonesets symlink. Layer 29 adds the
pgsodium getkey symlink to the combined output. The two resulting
NAR hashes and sizes differ from the registered originals. NAR records
symlink targets as text, so these digests cover the links themselves.
The result retains all differences and 5,847 derivation files remain
outside the calculation. Full license attribution, delivered notices and
OCI publisher authentication remain open.

From the repository root, use the exact retained `postgres.tar` Docker
export. The tool hashes a private copy of the archive, checks the OCI
layout and its Linux ARM64 index descriptor, and verifies the manifest,
configuration and all 29 compressed layers. It reads Nix records without
unpacking them into the host file tree.
[Export digest](../P0-05-supabase-image-license-inventory/archive-evidence.json)
· [Nix archive format](https://github.com/NixOS/nix/blob/2.34.6/doc/manual/source/protocols/nix-archive/index.md)

```sh
(
  set -eu
  : "${postgres_archive:?Set the locked PostgreSQL archive path}"
  pg_nar_replay=$(mktemp -d)
  pg_nar_evidence=evidence/P0-05-postgres-nar-content
  python3 -I -B -S "$pg_nar_evidence/verify.py" --archive "$postgres_archive" > "$pg_nar_replay/result.json"
  gzip -dc "$pg_nar_evidence/verification.json.gz" > "$pg_nar_replay/expected.json"
  cmp "$pg_nar_replay/result.json" "$pg_nar_replay/expected.json"
)
```
