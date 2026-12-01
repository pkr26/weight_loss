# PostgreSQL ELF scanner row ownership

All seven original generic scanner rows refer to eight regular
ARM64 ELF files in eight active Nix outputs. The source location
records match layer 4, its compressed digest and its uncompressed
DiffID. The primary Nix scanner locations bind the exact registry
database in the same layer. The report retains scanner identities, original license
fields, each file's SHA-256 and size, and the owning initial and final
NAR values. Ownership leaves the open license terms with each Nix
output.
[Complete report](verification.json)
· [Nix content verification](../P0-05-postgres-nar-content/README.md)

- The generic Bash `5.2.26` row maps to Nix Bash `5.2p26`. Generic
  Kerberos `1.21.2` maps to Nix `libkrb5`.
- The Kerberos `1.22.1` row records two different file hashes and Nix
  owner IDs, `ffbf8502d2907349` and `c6bbc26e28abd468`.
- The PostgreSQL owner's final NAR changes after a symlink addition
  under `share/postgresql/timezonesets`. That symlink sits outside
  the executable and ancestor paths for `bin/postgres`.

Replay from the repository root using the exact retained `postgres.tar`
and original raw `postgres-syft.json` from the image inventory run.
[Image archive identity](../P0-05-supabase-image-license-inventory/archive-evidence.json)
· [Original inventory](../P0-05-supabase-image-license-inventory/inventory-summary.json)

```sh
(
  set -eu
  : "${postgres_archive:?Set the locked PostgreSQL archive path}"
  : "${postgres_syft:?Set the original raw Syft report path}"
  pg_elf_replay=$(mktemp -d)
  pg_elf_evidence=evidence/P0-05-postgres-binary-ownership
  python3 -I -B -S "$pg_elf_evidence/verify.py" --archive "$postgres_archive" --syft "$postgres_syft" \
    > "$pg_elf_replay/verification.json"
  cmp "$pg_elf_replay/verification.json" "$pg_elf_evidence/verification.json"
)
```
