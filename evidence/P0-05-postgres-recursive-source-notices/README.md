# PostgreSQL recursive source notices

All 28 retained recursive source recipes use the same verified fetchzip
script and root-stripping settings. The replay builds canonical NAR
hashes from the stripped archive trees. It preserves regular file bytes,
owner executable flags, byte-sorted child names and literal symlink
targets. The recipe is read as data. All 28 outcomes matched their
recipe's recursive SHA-256.
[Verification report](verification.json)
· [Pinned fetchzip recipe](https://github.com/NixOS/nixpkgs/blob/fb7944c166a3b630f177938e478f0378e64ce108/pkgs/build-support/fetchzip/default.nix#L78-L114)
· [Nix 2.34.6 NAR format](https://github.com/NixOS/nix/blob/2.34.6/doc/manual/source/protocols/nix-archive/index.md)

The 26 initial public downloads succeeded. The original Plan Filter
and Safeupdate URLs both returned HTTP 404. The publisher's renamed
Plan Filter repository returned the exact commit tree. The Nix cache
returned the Safeupdate source object. Its NAR size and hash match the
fixed recursive output. Its descriptor identifies the compressed
object by hash, declares an empty reference set and names a different
deriver from the image recipe. The result preserves both deriver
identities and uses the pinned content hash to verify the match. The
records retain the original requests and both successful recoveries.
[Original download observations](download-attempts.json)
· [Recovery observations](recovery-observations.json)
· [Plan Filter commit](https://github.com/pgexperts/pg_plan_filter/commit/5081a7b5cb890876e67d8e7486b6a64c38c9a492)
· [Safeupdate cache metadata](safeupdate.narinfo.gz)

The notice archive preserves 29 files across the 28 source trees.
The pgTAP 1.3.1 and 1.3.3 notices reproduce lines 94–113 from each
verified README. Their original paths, complete file digests and
selected line ranges are retained. Complete patched-package terms,
transitive licensing and distribution notices remain open.
[Notices](source-notices.tar.gz)

## Replay

Use the exact retained image and owned source cache. The cache contains
the 27 matched GitHub archive bodies in `archives/` with their
32-character Nix store identifiers as filenames, and the verified
`safeupdate-source.nar.xz` beside that directory. The output path must
be new.
[Image archive identity](../P0-05-supabase-image-license-inventory/archive-evidence.json)

```sh
(
  set -eu
  : "${postgres_archive:?Set the locked PostgreSQL archive path}"
  : "${postgres_recursive_cache:?Set the retained recursive source cache}"
  pg_recursive_evidence=evidence/P0-05-postgres-recursive-source-notices
  pg_recursive_replay=$(mktemp -d)
  python3 -I -B -S "$pg_recursive_evidence/verify.py" --image "$postgres_archive" \
    --source-cache "$postgres_recursive_cache" --notices "$pg_recursive_replay/source-notices.tar.gz" \
    > "$pg_recursive_replay/verification.json"
  cmp "$pg_recursive_replay/verification.json" "$pg_recursive_evidence/verification.json"
  cmp "$pg_recursive_replay/source-notices.tar.gz" "$pg_recursive_evidence/source-notices.tar.gz"
)
```
