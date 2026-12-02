# PostgreSQL GMP mixed-origin source exception

The authenticated recovered GMP recipe for owner `97d3452c4b8727ce`
declares the GNU mirror first and an FTP address second. The scoped
HTTPS expansion of the GNU mirror returned HTTP 200 and the same
2,643,888-byte archive locked by the two exact source recipes. The
report preserves the original vector and source classification, the
actual HTTPS response, and the distinct recipe and owner identities.
The verifier replays both authenticated recipes and checks the declared
source path and the exact selected dependency output.
[Verification](verification.json)
· [HTTPS observation](observation.json)
· [GNU release archive](https://ftp.gnu.org/gnu/gmp/)

The new download reproduces both earlier notice files byte for byte.
The notice archive already retains `COPYING` and `COPYING.LESSERv3`
under the verified source hash. The image's two registered owner
outputs retain distinct identities.
[Earlier notice archive](../P0-05-postgres-flat-source-notices/source-notices.tar.gz)
· [Recovered source coordinates](../P0-05-postgres-resolved-cache-sources/README.md)

Replay with the retained GNU HTTPS archive and selected macOS Swift
toolchain.

```sh
scope=evidence/P0-05-postgres-gmp-source-exception
python3 -I -B -S "$scope/verify.py" --archive "$gmp_gnu_archive"
```
