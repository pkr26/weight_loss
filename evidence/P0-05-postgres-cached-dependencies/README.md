# PostgreSQL cached direct dependency verification

The verifier authenticates all 52 NixOS cache descriptors identified by
the direct dependency survey. All 52 exact object requests returned HTTP
200. The checks reproduced each compressed hash and size, signed NAR hash
and size, text content address and exact store path. Each NAR contains
one regular Linux ARM64 derivation file. The inspected input source and
derivation paths reproduce the signed reference set for every recipe.
[Verification report](verification.json)
· [Direct dependency survey](../P0-05-postgres-missing-dependencies/README.md)

The original request receipt retains the selected transfer headers,
HTTP outcomes and compressed objects. Its uncompressed SHA-256 is
`567b8a343f0af1ccb797cf21c725d41086200c491a038ff993e1aca4e391f6eb`.
These bytes support the next source-coordinate replay. Source archive
and license notice verification remain pending for those declarations.
[Download receipt](downloads.json.gz)

Replay on the selected macOS Swift toolchain with the tracked receipt.

```sh
scope=evidence/P0-05-postgres-cached-dependencies
python3 -I -B -S "$scope/verify.py" --responses "$scope/downloads.json.gz"
```
