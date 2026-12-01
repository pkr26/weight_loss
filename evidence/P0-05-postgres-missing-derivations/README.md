# PostgreSQL missing derivation cache lookup

The reviewed source-coordinate report identifies 72 active scanner
owners grouped under 56 exact derivation paths absent from the image.
Both public caches received one HTTPS GET for each path. NixOS returned
25 matching descriptors covering 38 owners and 31 HTTP 404 responses.
The Supabase PostgreSQL cache returned 56 HTTP 404 responses. The
positive control on each cache returned its expected descriptor.
[Survey receipt](observations.json.gz)
· [Exact image source coordinates](../P0-05-postgres-nix-source-coordinates/verification.json.gz)

The receipt retains response codes, body lengths, hashes and bytes for
all 114 completed requests, including the positive controls. Its
uncompressed SHA-256 is
`19966f5bcf17d15932d4776a0de9abbb61be26671d9c4ece95032238200a2e38`.
The 25 candidates describe store objects for later recipe verification.
Source license attribution and cache signature verification for these
recipes remain pending.

Replay from the repository root with the system curl and a network
connection. The live result records its own timestamps and cache status.

```sh
python3 -I -B -S evidence/P0-05-postgres-missing-derivations/discover.py
```

[Pinned Supabase cache configuration](https://github.com/supabase/postgres/blob/18464f5d928cc2bfb2f9d5b018894d808f5c705f/Dockerfile-17#L24-L29)
· [Nix cache protocol](https://nix.dev/manual/nix/2.36/protocols/binary-cache/narinfo)
