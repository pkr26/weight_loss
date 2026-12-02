# PostgreSQL notices from recovered recursive sources

The four verified recipes cover six owners. Each authenticated
derivation uses the same reviewed root-stripping fetchzip settings.
All four requested GitHub archives returned HTTP 200. The canonical
root-stripped NAR hash and size were reproduced from each archive.
[Verification report](verification.json)
· [Download observations](download-attempts.json)
· [Pinned fetchzip recipe](https://github.com/NixOS/nixpkgs/blob/fb7944c166a3b630f177938e478f0378e64ce108/pkgs/build-support/fetchzip/default.nix#L78-L114)

The deterministic collection preserves six notices from libcap-ng,
Public Suffix List, Brotli and Zstd. The verification report retains the
original source path, archive hash and each notice's raw SHA-256. The
libxml2 origin exception and remaining dependency terms remain open.
[Notice archive](source-notices.tar.gz)
· [Resolved coordinates](../P0-05-postgres-resolved-cache-sources/README.md)

Replay on the selected macOS Swift toolchain. The owned source cache
contains the four original archive bodies, named by their 32-character
Nix store identifiers. Choose a new notice output path.

```sh
scope=evidence/P0-05-postgres-recovered-recursive-notices
python3 -I -B -S "$scope/verify.py" --archives "$postgres_recursive_sources" \
  --notices "$postgres_notice_output"
```
