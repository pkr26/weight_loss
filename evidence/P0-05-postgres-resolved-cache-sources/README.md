# PostgreSQL sources with authenticated direct dependencies

The verifier combines 5,847 original image recipes, 25 cached owner
recipes and 52 cached direct dependencies. All 38 recovered owners have
complete direct dependency evidence in the resulting 5,924-file
inventory. Their 39 declared associations have locked hashes across
26 distinct source outputs. The Nix copy layer contains none of those
outputs.
[Verification report](verification.json)
· [Verified dependencies](../P0-05-postgres-cached-dependencies/README.md)

The reviewed origin checks admit 35 associations across 34 owners and
24 distinct outputs. Twenty use flat hashes and four use recursive
hashes. Twenty-three of those outputs are new to this evidence. Three
libxml2 owners and one GMP owner retain verified hashes with unconfirmed
origins. The glibc and GMP outputs match their earlier exact paths and
hashes. The report preserves the selected recipe for each owner.
[Earlier verified coordinates](../P0-05-postgres-nix-source-coordinates/README.md)

Replay with the exact locked PostgreSQL OCI archive and selected macOS
Swift toolchain. The tracked cache receipts support offline replay.
[Image archive identity](../P0-05-supabase-image-license-inventory/archive-evidence.json)

```sh
python3 -I -B -S evidence/P0-05-postgres-resolved-cache-sources/verify.py \
  --image "$postgres_archive"
```
