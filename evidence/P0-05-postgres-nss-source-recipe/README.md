# Authenticated NSS source recipe and fixed output metadata

The NixOS Ed25519 key verified the selected recipe and recursive output
descriptors. The recipe download returned HTTP 200 and matched its
compressed digest, signed NAR, exact text store address and six input
references. Its `out` term matches the exact fixed source path and
SHA-256 in the independently signed output metadata.
[Verification report](verification.json) · [Recipe response](recipe-response.json)
· [Reviewed NSS trace](../P0-05-postgres-nss-source-trace/README.md)

The selected recipe declares NSS revision `NSS_3_117_RTM`, the GitHub
source archive and the root-strip hook. The recursive source fingerprint
binds the exact path, NAR hash, 190,466,784-byte size and empty reference
set. The canonical path follows the Nix SHA-256 archive-addressing rules.
The receipt preserves the output descriptor's alternate unsigned recipe
hint. Source tree bytes and certificate notices remain open.
[Nix store path specification](https://nix.dev/manual/nix/2.32/protocols/store-path)

The retained report SHA-256 is
`8b3d1d26abf81e3ce388c179aea03daeeec968ef328b21b7798224d60a6c6d69`.
The receipt provides an offline replay of the selected recipe object.

```sh
python3 -I -B -S evidence/P0-05-postgres-nss-source-recipe/verify.py \
  --responses evidence/P0-05-postgres-nss-source-recipe/recipe-response.json
```
