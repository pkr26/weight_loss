# PostgreSQL cached derivation verification

The 25 NixOS descriptors from the verified cache survey cover 38 active
PostgreSQL image package entries. CryptoKit verified each cache signature
using the published NixOS Ed25519 key. Every exact object URL returned
HTTP 200 and delivered the expected XZ bytes. The verifier matched
25 compressed file hashes and sizes, signed NAR hashes and sizes,
text content addresses and full Nix store paths. Each NAR contained one
regular derivation file. Its input references and named ARM64 recipe
outputs match the signed descriptor and all 38 owner entries.
[Verification](verification.json)
· [Original survey](../P0-05-postgres-missing-derivations/README.md)

The download receipt preserves the original GETs, selected transfer
headers, compressed bytes and recorded curl version. Its uncompressed
SHA-256 is
`63475affefde17c9029453338b95705e494ac65d272c37c8080f89c46a09a4ee`.
The signature covers the requested path, NAR hash, size and sorted
references. The independent compressed and text-hash checks bind the
downloaded bytes to those signed fields. The 31 recipes that returned
404 on both caches remain in the survey. Source license attribution for
the recovered recipes and OCI publisher authentication remain open.
[Download receipt](downloads.json.gz)
· [Nix signature fingerprint](https://github.com/NixOS/nix/blob/2.34.6/src/libstore/path-info.cc#L43-L54)
· [Text store path](https://github.com/NixOS/nix/blob/2.34.6/src/libstore/store-dir-config.cc#L72-L147)

Replay from the repository root on the selected macOS Swift toolchain.
The tracked compressed bytes support an offline replay.

```sh
scope=evidence/P0-05-postgres-cached-recipes
python3 -I -B -S "$scope/verify.py" --responses "$scope/downloads.json.gz"
```
