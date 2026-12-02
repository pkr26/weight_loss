# PostgreSQL recovered-recipe source coordinates

The verifier replays all 25 authenticated cache recipes and reads all
5,847 original derivation files from the locked image. It checks the
disjoint inventories and joins 38 recovered owners back to the scanner
and the actual SQLite registry. The combined inventory holds 5,872
recipes. The owners declare 39 source associations across 26 distinct
paths. All 38 owners have uninspected direct dependencies. The exact
union contains 52 absent dependency files.
[Verification report](verification.json)
· [Authenticated cached recipes](../P0-05-postgres-cached-recipes/README.md)
· [Original image coordinates](../P0-05-postgres-nix-source-coordinates/README.md)

One available direct child names the exact flat util-linux 2.41.2
source. The report records the selected output, child SHA-256, upstream
URL and expected source digest. Three sibling recipes remain absent for
that owner. The source association and owner remain unresolved under
the reviewed dependency coverage rule.

Replay with the exact locked PostgreSQL OCI archive and the selected
macOS Swift toolchain. The retained cache bodies support offline replay.
[Image archive identity](../P0-05-supabase-image-license-inventory/archive-evidence.json)

```sh
python3 -I -B -S evidence/P0-05-postgres-cached-source-coordinates/verify.py \
  --image "$postgres_archive"
```
