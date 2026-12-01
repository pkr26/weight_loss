# Edge Rust dependency source paths

The verifier reads the Rust 1.82.0 library lock from the checksum-verified
source release and checks its Git blob. It binds nine exact crates.io
archives to published sparse index checksums. Eight checksums match the
Rust library lock. The `hashbrown` version also occurs in the Edge lock.
Its Edge and Rust source path observations retain their separate origins.
[Registry index records](registry-index-records.json.gz)
· [Rust release evidence](../P0-05-edge-rust-toolchain-notices/README.md)
· [Verifier](verify-vendored.py)

All 54 remapped `/rust/deps` witnesses have a matching relative path and
line in their published packages. Each recorded interval fits inside the
locked executable's text. The report retains 19 notice candidate rows and
14 distinct notice byte sequences. The pinned bootstrap source maps either
the vendor directory or the Cargo registry source directories to
`/rust/deps`, depending on its configuration.
[Pinned bootstrap source](rust-builder.rs.gz)
· [Full verification report](verification.json.gz)

The seven alternate Cargo paths are absent from the two verified
`compiler_builtins` archive versions. Their build scripts refer to an
external compiler runtime root through `RUST_COMPILER_RT_ROOT`. The report
keeps all seven unresolved and preserves exact numbered source ranges for
the directory configuration and conditional C compiler call. The external
root and build options used for the shipped binary, complete dependency
attribution and image notice delivery remain open.
[Official compiler_builtins index](https://index.crates.io/co/mp/compiler_builtins)

## Replay

From the repository root, set `edge_vendored_crates` to the nine-archive
cache, `edge_rust_source` to the official Rust 1.82.0 source archive and
`edge_wheels` to the pinned Tomli directory. Add `--fetch` to the verifier
invocation to populate an empty cache from the pinned index records.
The documented invocation uses the local cache.
[Official source archive](https://static.rust-lang.org/dist/2024-10-17/rust-src-1.82.0.tar.xz)
· [Pinned Tomli wheel](https://pypi.org/project/tomli/2.2.1/#files)

```sh
(
  set -eu
  : "${edge_vendored_crates:?Set the crate cache}" "${edge_rust_source:?Set the Rust archive path}"
  : "${edge_wheels:?Set the wheel directory}"
  edge_wheels=$(CDPATH= cd -P -- "$edge_wheels" && pwd -P) || exit
  (
    cd -- "$edge_wheels" || exit
    shasum -a 256 -c <<'CHECKSUMS'
cb55c73c5f4408779d0cf3eef9f762b9c9f147a77de7b258bef0a5628adc85cc  tomli-2.2.1-py3-none-any.whl
CHECKSUMS
  ) || exit
  edge_evidence=evidence/P0-05-edge-rust-vendored
  edge_replay=$(mktemp -d) || exit
  python3 -I -B -S -c '
import runpy
import sys

sys.path.insert(0, sys.argv[1])
sys.argv = sys.argv[2:]
runpy.run_path(sys.argv[0], run_name="__main__")
' "$edge_wheels/tomli-2.2.1-py3-none-any.whl" "$edge_evidence/verify-vendored.py" \
    --crate-cache "$edge_vendored_crates" --rust-source "$edge_rust_source" > "$edge_replay/verification.json"
  gzip -dc "$edge_evidence/verification.json.gz" > "$edge_replay/expected.json"
  cmp "$edge_replay/expected.json" "$edge_replay/verification.json"
)
```
