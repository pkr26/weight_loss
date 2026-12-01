# Edge compiler runtime relocation values

The verifier reads the exact ARM64 compiler-runtime objects and
locked executable from the previous correspondence check. It
decodes the 14 recorded linked instruction words and reads their
original ELF relocation operands. Five page/offset pairs resolve
to linked data. Three calls resolve through the PLT and GOT to
`getauxval@GLIBC_2.17`. The remaining call reaches the verified
constructor identified by its original local section symbol.
The import tables match the actual `PT_DYNAMIC` pointers. The
required version's name and ELF hash match its indexed loader
record. The linked BSS objects fit inside writable load memory,
and the read-only literal reproduces all eight archive bytes.
[Prior correspondence](../P0-05-edge-compiler-runtime/README.md)
· [AArch64 ELF ABI](https://github.com/ARM-software/abi-aa/blob/2025Q4/aaelf64/aaelf64.rst)
· [Full result](verification.json.gz)

Set `edge_rust_std` to the official Rust 1.82.0 ARM64 GNU archive,
`edge_executable` to the locked Edge ELF and `edge_wheels` to the
directory containing the pinned wheels. Run from the repository root.
[Official Rust archive](https://static.rust-lang.org/dist/2024-10-17/rust-std-1.82.0-aarch64-unknown-linux-gnu.tar.xz)
· [Locked executable](../P0-05-edge-v8-archive/README.md)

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
  evidence=evidence/P0-05-edge-relocation-values
  replay=$(mktemp -d) || exit
  python3 -I -B -S -c '
import runpy
import sys

sys.path[:0] = sys.argv[1:3]
sys.argv = sys.argv[3:]
runpy.run_path(sys.argv[0], run_name="__main__")
' "$edge_wheels/pyelftools-0.32-py3-none-any.whl" \
    "$edge_wheels/tomli-2.2.1-py3-none-any.whl" "$evidence/verify-relocations.py" \
    --rust-std "$edge_rust_std" --executable "$edge_executable" > "$replay/verification.json"
  gzip -dc "$evidence/verification.json.gz" > "$replay/expected.json"
  cmp "$replay/expected.json" "$replay/verification.json"
)
```
