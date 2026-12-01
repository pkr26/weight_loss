# Edge Rust source witnesses

The ARM64 manifest is
`sha256:3115aa7254d84e35704fad8abbcef7e759b645213ffb3b9238a7862659b704c2`.
The BuildKit statement ties that manifest to upstream commit
`db47af5264be7a6e649d9488cc4f3f0da16ff875` in two VCS fields. Its builder ID is
empty and the statement has no verified publisher signature. The pinned
GitHub commit response identifies tree `9091dae98476c241ee383ad283a75542bb75f4ea`.
The build recipe uses a standard Cargo release build. Both the upstream
toolchain file and the Rust producer in the image's debug information
identify Rust 1.82.0. Neither ELF has a `.dep-v0` section.
[BuildKit statement](buildkit-statement.json)
· [Commit response](upstream-commit.json)
· [Pinned build recipe](https://github.com/supabase/edge-runtime/blob/db47af5264be7a6e649d9488cc4f3f0da16ff875/Dockerfile#L18-L43)
· [Pinned toolchain](https://github.com/supabase/edge-runtime/blob/db47af5264be7a6e649d9488cc4f3f0da16ff875/rust-toolchain.toml)

Each reported group has a positive DWARF line interval in the binary's
file-backed `.text` section. File counts represent normalized path strings.
Interval counts can include overlapping ranges across compilation units.
Crates.io groups record a Cargo.lock checksum for the matching name and
version. Git groups record the checkout repository and revision with
candidate lock packages. Tracked workspace paths can include vendored
code. Missing witnesses leave package linkage undetermined. The full
source, binaries and notices still need separate attribution.
[Scanner](edge-rust-witnesses.py)
· [Witness report](witnesses.json.gz)
· [Paired ELF receipt](../P0-05-edge-elf-dependencies/closure.json)

The scan recorded 430 of 813 crates.io package versions, all three Git
repositories represented in the lock, six toolchain library groups with
334 paths and 197 tracked workspace paths. It retains 383 registry entries
without a witness and 1,950 unattributed paths. The uncompressed report SHA-256 is
`417dc3b3fb3555f04b6ed799091ddcdeb42a4cae14312511fe8a54160492c7a7`.

## Replay

Use the two ELF files extracted from the locked image and the two listed
wheels. Verify wheel hashes before loading either wheel. The scanner
verifies the uncompressed source metadata and both ELF files. From the
repository root, set `edge_elf` to the paired ELF directory and `edge_wheels`
to the verified wheel directory.

| Wheel | SHA-256 |
| --- | --- |
| `pyelftools-0.32-py3-none-any.whl` | `013df952a006db5e138b1edf6d8a68ecc50630adbd0d83a2d41e7f846163d738` |
| `tomli-2.2.1-py3-none-any.whl` | `cb55c73c5f4408779d0cf3eef9f762b9c9f147a77de7b258bef0a5628adc85cc` |

[pyelftools files](https://pypi.org/project/pyelftools/0.32/#files)
· [Tomli files](https://pypi.org/project/tomli/2.2.1/#files)

```sh
(
  set -eu
  : "${edge_elf:?Set the ELF directory}" "${edge_wheels:?Set the wheel directory}"
  edge_evidence=evidence/P0-05-edge-rust-linkage
  edge_wheels=$(CDPATH= cd -P -- "$edge_wheels" && pwd -P) || exit
  (
    cd -- "$edge_wheels" || exit
    shasum -a 256 -c <<'CHECKSUMS'
013df952a006db5e138b1edf6d8a68ecc50630adbd0d83a2d41e7f846163d738  pyelftools-0.32-py3-none-any.whl
cb55c73c5f4408779d0cf3eef9f762b9c9f147a77de7b258bef0a5628adc85cc  tomli-2.2.1-py3-none-any.whl
CHECKSUMS
  ) || exit
  edge_replay=$(mktemp -d) || exit
  gzip -dc "$edge_evidence/Cargo.lock.gz" > "$edge_replay/Cargo.lock"
  gzip -dc "$edge_evidence/upstream-tree.json.gz" > "$edge_replay/upstream-tree.json"
  export PYTHONDONTWRITEBYTECODE=1
  export PYTHONPATH="$edge_wheels/pyelftools-0.32-py3-none-any.whl:$edge_wheels/tomli-2.2.1-py3-none-any.whl"
  python3 "$edge_evidence/test_edge_rust_witnesses.py"
  python3 "$edge_evidence/edge-rust-witnesses.py" \
    --binary "$edge_elf/edge-runtime" --debug "$edge_elf/edge-runtime.debug" \
    --lock "$edge_replay/Cargo.lock" --upstream-tree "$edge_replay/upstream-tree.json" \
    --elf-receipt evidence/P0-05-edge-elf-dependencies/closure.json > "$edge_replay/witnesses.json"
  gzip -dc "$edge_evidence/witnesses.json.gz" > "$edge_replay/expected.json"
  cmp "$edge_replay/expected.json" "$edge_replay/witnesses.json"
)
```
