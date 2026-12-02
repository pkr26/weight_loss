# PostgreSQL advertised recipe bytes

All 40 NixOS descriptor signatures verified and all 40 object downloads
returned HTTP 200. Each object matched its compressed digest, signed NAR
hash and size, Nix text store address and complete input reference set.
The report retains the 21 advertised recipe paths missed during lookup.
[Verification report](verification.json) · [Raw downloads](downloads.json.gz)

The authenticated recipes declare each of the 41 advertised store paths
exactly once. One recipe declares two of those paths. All 41 matching
declarations are input-addressed. The signed recipe evidence establishes
the declarations and leaves build attribution, source dependencies and
license notices open.
[Output metadata](../P0-05-postgres-output-cache-signatures/README.md)
· [Recipe lookup](../P0-05-postgres-advertised-recipe-cache/README.md)

The verification report SHA-256 is
`57df23ad19179ede716dc614e8c0bfcb6fa96f51feeb6181e684c0b0f0f7dde8`.
The uncompressed download receipt SHA-256 is
`a641aacde9f7bcbaa73013f868f2bb15aad1f425b6ff050b80f50a4e5df71efd`.
The retained receipts can be replayed offline. A fresh acquisition uses
the same authenticated candidate set and writes a new destination atomically.
Replay recognizes compressed or plain receipts by their bytes and checks
the exact request identity, UTC timestamp and transport fields.

```sh
python3 -I -B -S evidence/P0-05-postgres-advertised-recipe-bytes/verify.py \
  --responses evidence/P0-05-postgres-advertised-recipe-bytes/downloads.json.gz
```
