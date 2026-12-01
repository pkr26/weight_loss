# PostgreSQL notice files from the pinned image

The archive preserves the exact bytes of 13 files in seven verified Nix
outputs. The manifest records each original path, file digest and size,
scanner package/version, and matched final NAR. The preserved files
include the notices under Groonga's H3, flot, jQuery UI, Onigmo and xsimd
subdirectories. The scanner's empty license declarations are retained.
[Notice archive](in-image-notices.tar.gz) · [Manifest](verification.json)

The archive covers the 13 observed in-image files. It leaves 267 other
Nix scanner rows and full terms and dependency attribution for the seven
outputs open. Distribution still needs a reviewed notice bundle.
[Source notice inventory](../P0-05-postgres-nix-closure/notice-candidates.json)
· [NAR verification](../P0-05-postgres-nar-content/README.md)

Use the previously captured, digest-locked `postgres.tar` from the
repository root. The new notice archive path must be absent.
[Image export evidence](../P0-05-supabase-image-license-inventory/archive-evidence.json)

```sh
(
  set -eu
  : "${postgres_archive:?Set the locked PostgreSQL archive path}"
  pg_notices_replay=$(mktemp -d)
  pg_notices_evidence=evidence/P0-05-postgres-shipped-notices
  python3 -I -B -S "$pg_notices_evidence/collect.py" --archive "$postgres_archive" \
    --notices "$pg_notices_replay/in-image-notices.tar.gz" > "$pg_notices_replay/verification.json"
  cmp "$pg_notices_replay/in-image-notices.tar.gz" "$pg_notices_evidence/in-image-notices.tar.gz"
  cmp "$pg_notices_replay/verification.json" "$pg_notices_evidence/verification.json"
)
```
