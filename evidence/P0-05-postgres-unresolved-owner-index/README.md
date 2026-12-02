# PostgreSQL unresolved owner output index

The exact image and authenticated cache inventory contains 5,924
derivations. The output index recovered 7,687 declarations over 7,404
store paths, including the three `builtin:buildenv` profile outputs. It
joins 178 unresolved scanner owners to their actual image registry
entries and keeps every observed matching path and output name.
The profile reader checks the literal term and the recorded package
selection format without evaluating the builder.
[Verification report](verification.json)
· [Source input inventory](../P0-05-postgres-resolved-cache-sources/README.md)
· [Pinned profile term reader](https://github.com/NixOS/nix/blob/2.34.6/src/libstore/builtins/buildenv.cc#L169-L189)

| Image registry | One matching output | Multiple matching outputs | No matching output |
| --- | ---: | ---: | ---: |
| No registered derivation | 17 | 1 | 126 |
| Registered derivation absent | 34 | 0 | 0 |

The 53 matching entries all occur in the original image's recipes.
Keyutils `1.6.3-lib` has two exact path matches. The 34 owners with
absent registered recipes retain those identities and their alternate
observed recipe paths. Source and license attribution remain open for
this owner scope.

Replay with the locked PostgreSQL OCI archive and selected macOS Swift
toolchain. The tracked cache receipts support offline replay.
[Image archive identity](../P0-05-supabase-image-license-inventory/archive-evidence.json)

```sh
python3 -I -B -S evidence/P0-05-postgres-unresolved-owner-index/verify.py \
  --image "$postgres_archive"
```
