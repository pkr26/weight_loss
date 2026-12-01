# Edge Rust toolchain source notice evidence

The Rust 1.82.0 release manifest, detached checksums, source archive and
archive commit markers agree on the selected distribution. The verifier
checks the compressed source archive SHA-256 before reading its members.
It also checks the retained detached checksum and signature file bytes.
Cryptographic verification of those signatures remains open.
[Release receipts](release-artifacts.json)
· [Official source archive](https://static.rust-lang.org/dist/2024-10-17/rust-src-1.82.0.tar.xz)
· [Release announcement](https://blog.rust-lang.org/2024/10/17/Rust-1.82.0/)

Rust commit `f6e511eec7342f59a25f7c0534f1dbea00d01b14` binds the
`backtrace` and `stdarch` submodules. The report reconstructs 24 Git trees
and confirms one released source file and line for each of the six
approved library witness groups. It binds seven Cargo manifests and
11 notice files to their exact Git blobs. All seven source manifests
declare MIT or Apache 2.0. The compressed report preserves six distinct
notice byte sequences and lists five extra notice paths in the archive.
Each recorded address interval is inside the executable's file-backed text.
[Git source packet](source-git-packet.json.gz) · [Verification report](verification.json.gz)
· [Verifier](verify-rust-source.py)
· [Pinned Rust notices](https://github.com/rust-lang/rust/blob/f6e511eec7342f59a25f7c0534f1dbea00d01b14/COPYRIGHT)

The report covers six source-line witnesses. Other compiler and vendored
dependency attribution, image notice delivery and publisher signatures
remain open.
[Approved Edge Rust witness scope](../P0-05-edge-rust-linkage/README.md)

## Replay

From the repository root, set `edge_rust_source` to the downloaded official
source archive and `edge_wheels` to the directory containing the pinned
Tomli 2.2.1 wheel. The replay verifies the wheel before using isolated
Python to check the artifact and regenerate the report.
[Pinned Tomli wheel](https://pypi.org/project/tomli/2.2.1/#files)

```sh
(
  set -eu
  : "${edge_rust_source:?Set the Rust archive path}" "${edge_wheels:?Set the wheel directory}"
  edge_wheels=$(CDPATH= cd -P -- "$edge_wheels" && pwd -P) || exit
  (
    cd -- "$edge_wheels" || exit
    shasum -a 256 -c <<'CHECKSUMS'
cb55c73c5f4408779d0cf3eef9f762b9c9f147a77de7b258bef0a5628adc85cc  tomli-2.2.1-py3-none-any.whl
CHECKSUMS
  ) || exit
  edge_evidence=evidence/P0-05-edge-rust-toolchain-notices
  edge_replay=$(mktemp -d) || exit
  python3 -I -B -S -c '
import runpy
import sys

sys.path.insert(0, sys.argv[1])
sys.argv = sys.argv[2:]
runpy.run_path(sys.argv[0], run_name="__main__")
' "$edge_wheels/tomli-2.2.1-py3-none-any.whl" "$edge_evidence/verify-rust-source.py" \
    --archive "$edge_rust_source" > "$edge_replay/verification.json"
  gzip -dc "$edge_evidence/verification.json.gz" > "$edge_replay/expected.json"
  cmp "$edge_replay/expected.json" "$edge_replay/verification.json"
)
```
