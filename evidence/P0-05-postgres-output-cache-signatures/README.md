# PostgreSQL output cache signatures

Apple CryptoKit verified 131 Ed25519 signatures across 128 published
descriptors for 125 distinct image store paths. The full signed path,
NAR hash, NAR size and reference list match the original image's Nix
registry for every descriptor. The 128 lists include 68 empty sets and
44 self-references. All 62 active owners in the surveyed scope are covered.
[Verification report](verification.json) · [Survey](../P0-05-postgres-unmatched-output-cache/README.md)

| Cache | Registry descriptors | Verified signatures |
| --- | ---: | ---: |
| NixOS | 125 | 125 |
| Supabase PostgreSQL | 3 | 6 |

The two additional positive control signatures passed. The Supabase
control matches its registered image path and the NixOS control is a
published fixed source outside the registry. Ten negative controls
changing each signed field or using the other key were rejected. The
report retains all 124 HTTP misses and hashes each signed fingerprint.

Replay offline with the exact original SQLite file from layer 4 at
`nix/var/nix/db/db.sqlite`. The program takes a private byte-verified
snapshot and opens it in SQLite read-only immutable mode. It checks the
archive container before bounded decompression, replays the descriptor
bytes and uses the reviewed signature checker.
[Original image and database binding](../P0-05-postgres-nix-closure/README.md)

```sh
python3 -I -B -S evidence/P0-05-postgres-output-cache-signatures/verify.py \
  --registry /path/to/layer-4/db.sqlite
```

The report SHA-256 is
`5fc7f067962f746feaad317c1a3121205b60aa46d1d65fbd5ad93478f90931f1`.
Signature verification covers the signed metadata tuple. The recipe
hints, upstream source and notice attribution, and OCI publisher
identity require separate evidence.
