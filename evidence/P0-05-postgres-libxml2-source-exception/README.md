# PostgreSQL libxml2 source origin exception

The authenticated libxml2 recipe locks one recursive output for three
package owners. Its single declared GNOME GitLab request includes the
exact `v2.15.1` tag query. The observed request followed one redirect
within `gitlab.gnome.org` and returned HTTP 200. The verified root-stripped
tree is 20,824,848 NAR bytes and matches the locked recursive SHA-256.
The report retains the specialized `postFetch` script hash and the
original inventory's origin status.
[Verification report](verification.json)
· [Request observations](probes.json)
· [GitLab archive API](https://docs.gitlab.com/api/repositories/#retrieve-file-archive)

The public NixOS descriptor has the same tree digest and exact size.
Its Ed25519 signature verifies under the published cache key. The
descriptor records a distinct cache derivation. The archive bytes come
from the exact GNOME GitLab request. The signed fields are the store
path, NAR hash, NAR size and references. The selected `Copyright` is the
1,314-byte regular file in the verified release tree.
[Original copyright file](Copyright)
· [Cache descriptor](source.narinfo.gz)
· [Nix signed fields](https://github.com/NixOS/nix/blob/2.34.6/src/libstore/path-info.cc#L43-L54)

Replay with the retained GitLab archive and the selected macOS Swift
toolchain. Choose an unused notice output path.

```sh
scope=evidence/P0-05-postgres-libxml2-source-exception
python3 -I -B -S "$scope/verify.py" --archive "$libxml2_gitlab_archive" \
  --notice "$libxml2_notice_output"
```
