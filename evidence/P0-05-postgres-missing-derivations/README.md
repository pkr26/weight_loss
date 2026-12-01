# PostgreSQL missing derivation cache lookup

The reviewed source-coordinate report identifies 72 active scanner
owners grouped under 56 exact derivation paths absent from the image.
Both public caches received one HTTPS GET for each path. NixOS returned
25 matching descriptors covering 38 owners and 31 HTTP 404 responses.
The Supabase PostgreSQL cache returned 56 HTTP 404 responses. The
positive control on each cache returned its expected descriptor.
[Survey receipt](observations.json.gz)
· [Exact image source coordinates](../P0-05-postgres-nix-source-coordinates/verification.json.gz)

The receipt retains response codes, selected transfer headers, body
lengths, hashes and bytes for all 114 completed requests. Its
uncompressed SHA-256 is
`2d16048f45b7688dac86caaf8e4727d989f1d2b55360950296e5e82ec5950104`.
The lookup checks each path and XZ object URL against its descriptor.
It checks the complete representation and the address of the recursive
positive control.
The 25 candidates describe store objects for later recipe verification.
Source license attribution and cache signature verification for these
recipes remain pending.

Replay from the repository root with system curl 8.4.0 or newer and a
network connection. The recorded survey used curl 8.7.1. The live result
records its own timestamps and cache status.

```sh
python3 -I -B -S evidence/P0-05-postgres-missing-derivations/discover.py
```

[Pinned Supabase cache configuration](https://github.com/supabase/postgres/blob/18464f5d928cc2bfb2f9d5b018894d808f5c705f/Dockerfile-17#L24-L29)
· [Nix cache protocol](https://nix.dev/manual/nix/2.36/protocols/binary-cache/narinfo)
