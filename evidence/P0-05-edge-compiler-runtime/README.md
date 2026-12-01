# Edge compiler runtime correspondence

The Rust 1.82.0 release manifest binds the ARM64 GNU standard library
archive to SHA-256 `1359ac1f3a123ae5da0ee9e47b98bb9e799578eefd9f347ff9bafd57a1d74a7f`.
The resolved `libcompiler_builtins-6d60f560e3825be6.rlib` has SHA-256
`d31a58c6f54abfe5868c8b91639bfbd3a91c331dba3559f8558a469407c719bb`.
The verifier also checks the release's inner version and Git revision.
[Archived release manifest](../P0-05-edge-rust-toolchain-notices/rust-release-manifest.toml.gz)
· [Official ARM64 GNU archive](https://static.rust-lang.org/dist/2024-10-17/rust-std-1.82.0-aarch64-unknown-linux-gnu.tar.xz)

The seven alternate Cargo paths reproduce their source line and
function-relative DWARF interval in the official archive. Six function
symbols span the seven witnesses. One function matches the locked ELF
throughout. The remaining five have a total of 14 differing instruction
words, all within ABI-defined immediate fields at recorded relocations.
The report keeps the affected offsets, masks, words, symbols and addends.
The two compiler-builtins version labels are the literal compilation
directories in the archive's DWARF.
[Earlier unexplained paths](../P0-05-edge-rust-vendored/README.md)
· [AArch64 ELF ABI](https://github.com/ARM-software/abi-aa/blob/main/aaelf64/aaelf64.rst)
· [Full report](verification.json.gz)

The source packet verifies the Rust release's `src/llvm-project` gitlink
and the LLVM commit, trees and file blobs for seven candidate source
paths, their CPU feature include parent and the compiler-rt notice.
The exact historical build root and invocation, final relocation target
values, complete runtime attribution, image notice delivery and publisher
signature verification remain open.
[Verified source packet](compiler-rt-source.json.gz)
· [Pinned bootstrap configuration](https://github.com/rust-lang/rust/blob/f6e511eec7342f59a25f7c0534f1dbea00d01b14/src/bootstrap/src/core/build_steps/compile.rs#L510-L535)
· [Pinned compiler-rt notice](https://github.com/rust-lang/llvm-project/blob/3a17f74904a74565c54cfac0d67026362d038698/compiler-rt/LICENSE.TXT)

## Replay

Set `edge_rust_std` to the official ARM64 GNU archive, `edge_executable`
to the locked Edge ELF and `edge_wheels` to the directory containing the
two pinned wheels. Run from the repository root.
[Locked ELF evidence](../P0-05-edge-v8-archive/README.md)
· [pyelftools 0.32 wheels](https://pypi.org/project/pyelftools/0.32/#files)
· [Tomli 2.2.1 wheels](https://pypi.org/project/tomli/2.2.1/#files)

```sh
(
  set -eu
  : "${edge_rust_std:?Set the Rust standard archive path}" "${edge_executable:?Set the Edge ELF path}"
  : "${edge_wheels:?Set the wheel directory}"
  edge_wheels=$(CDPATH= cd -P -- "$edge_wheels" && pwd -P) || exit
  (
    cd -- "$edge_wheels" || exit
    shasum -a 256 -c <<'CHECKSUMS'
013df952a006db5e138b1edf6d8a68ecc50630adbd0d83a2d41e7f846163d738  pyelftools-0.32-py3-none-any.whl
cb55c73c5f4408779d0cf3eef9f762b9c9f147a77de7b258bef0a5628adc85cc  tomli-2.2.1-py3-none-any.whl
CHECKSUMS
  ) || exit
  edge_evidence=evidence/P0-05-edge-compiler-runtime
  edge_replay=$(mktemp -d) || exit
  python3 -I -B -S -c '
import runpy
import sys

sys.path[:0] = sys.argv[1:3]
sys.argv = sys.argv[3:]
runpy.run_path(sys.argv[0], run_name="__main__")
' "$edge_wheels/pyelftools-0.32-py3-none-any.whl" \
    "$edge_wheels/tomli-2.2.1-py3-none-any.whl" "$edge_evidence/verify-compiler-runtime.py" \
    --rust-std "$edge_rust_std" --executable "$edge_executable" > "$edge_replay/verification.json"
  gzip -dc "$edge_evidence/verification.json.gz" > "$edge_replay/expected.json"
  cmp "$edge_replay/expected.json" "$edge_replay/verification.json"
)
```
