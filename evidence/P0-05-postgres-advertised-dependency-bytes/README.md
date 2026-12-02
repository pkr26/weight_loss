# PostgreSQL advertised direct dependency recipe bytes

All 126 NixOS Ed25519 descriptor signatures verified. All 126 object
downloads returned HTTP 200 and matched their compressed digests,
signed NAR hashes and sizes, and Nix text store addresses. The parsed
recipes match their complete signed input reference lists. The report
retains 243 associations with candidate owners, all 126 Supabase
metadata misses and 1,157 signed reference associations.
[Verification report](verification.json) · [Raw downloads](downloads.json.gz)
· [Original descriptor lookup](../P0-05-postgres-advertised-dependency-cache/README.md)

The cohort contains 125 `aarch64-linux` recipes and one `builtin:fetchurl`
recipe. Source declaration reconciliation and notice verification remain
open. The verification report SHA-256 is
`1a713b8d7598bb11e9c0d65bbd14bc353647316d941e8351f1cd96ab4c8c36cb`.
The uncompressed download receipt SHA-256 is
`201b797534b68cd0d1099243c971287a75fa13d76ce9aba425a0d315c83de197`.

Replay with the retained plain or gzip receipt. A new acquisition uses
the same bounded HTTPS transport and writes a new destination atomically.

```sh
python3 -I -B -S evidence/P0-05-postgres-advertised-dependency-bytes/verify.py \
  --responses evidence/P0-05-postgres-advertised-dependency-bytes/downloads.json.gz
```
