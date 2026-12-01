# PostgreSQL 17.6 source notice evidence

The locked image's PostgreSQL 17.6 derivation names the same source
archive as the official PostgreSQL release. Its flat SHA-256 and SRI
value match the published archive and checksum. The report ties that
derivation to the registered output and the previously verified
ARM64 `bin/postgres` file.
[Verification report](verification.json)
· [Official release](https://www.postgresql.org/ftp/source/v17.6/)
· [Pinned Supabase source configuration](https://github.com/supabase/postgres/blob/18464f5d928cc2bfb2f9d5b018894d808f5c705f/nix/config.nix#L52-L55)

The six direct patches are regular files from the image. The generated
locale patch digest covers the literal substitution reconstructed from
the stored template and recipe. The report preserves the ordered patch
paths, file targets and separate postPatch action. The known targets
leave the release's `COPYRIGHT` and `legal.sgml` outside their scope.
The pinned Supabase recipe declares the PostgreSQL License. Linked
binary reproducibility, extension licenses and release notice delivery
remain open.
[Pinned Supabase patches and postPatch](https://github.com/supabase/postgres/blob/18464f5d928cc2bfb2f9d5b018894d808f5c705f/nix/postgresql/generic.nix#L173-L203)
· [Supabase license metadata](https://github.com/supabase/postgres/blob/18464f5d928cc2bfb2f9d5b018894d808f5c705f/nix/postgresql/generic.nix#L284-L288)
· [Retained COPYRIGHT](notices/COPYRIGHT.txt)
· [Retained legal documentation](notices/legal.sgml)

## Replay

Use the exact retained image archive and the official 17.6 source
archive. The script reads file and recipe data with no evaluation of
build scripts. The original checksum response and exact notice files are
kept in this packet.
[Release archive checksum](postgresql-17.6.tar.bz2.sha256)
· [Image archive evidence](../P0-05-supabase-image-license-inventory/archive-evidence.json)

```sh
(
  set -eu
  : "${postgres_archive:?Set the locked PostgreSQL image archive path}"
  : "${postgres_source_archive:?Set the official PostgreSQL 17.6 source archive path}"
  pg_source_evidence=evidence/P0-05-postgres-server-source-notice
  pg_source_replay=$(mktemp -d)
  python3 -I -B -S "$pg_source_evidence/verify.py" --image "$postgres_archive" \
    --upstream "$postgres_source_archive" > "$pg_source_replay/verification.json"
  cmp "$pg_source_replay/verification.json" "$pg_source_evidence/verification.json"
)
```
