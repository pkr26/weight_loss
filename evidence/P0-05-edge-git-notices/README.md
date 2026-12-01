# Edge Cargo Git checkout notice evidence

The approved Rust witnesses and Cargo.lock record two remaining Git
checkouts. The source packet captures both exact Git commits, their
tree listings and the selected source, manifest and notice bytes. The
verifier reconstructs 105 Git trees and checks the retained blobs.
For each checkout it verifies the source file and line of the positive
repository-level code witness.
[Source packet](source-checkouts.json.gz) · [Verifier](verify-checkouts.py)
· [Verification report](verification.json)

`eszip` declares MIT and has `LICENSE` at the checkout root.
`deno_core`, `deno_ops` and `serde_v8` inherit MIT from the pinned
workspace, whose root notice is `LICENSE.md`. The `deno_core` repository
witness points to a file under `core`. The other two manifest matches
remain source candidates. The checkout notice scan covers regular files
matching the reviewed filename rule and keeps nested or generated
attribution outside this evidence.
[eszip notice](https://raw.githubusercontent.com/supabase/eszip/45d5a22e8629170a6cb7d3c25d1e676c084a126f/LICENSE)
· [deno_core notice](https://raw.githubusercontent.com/supabase/deno_core/59ed635ef9f7c00cd13e9e08ca532394c949076a/LICENSE.md)

The packet covers these two repositories. The Rusty V8 checkout notice
has separate evidence. Complete source-to-binary mapping, notice delivery
in the image and publisher signature verification remain open. The
uncompressed verification report SHA-256 is
`178252d0559633aea3e59e0d6f7816c5d1e0f7df6003acb4b28eaf542cd0761d`.
[Rusty V8 notice evidence](../P0-05-edge-v8-notices/README.md)

## Replay

From the repository root, set `edge_wheels` to the directory containing
the exact Tomli 2.2.1 wheel. The replay checks the wheel before using it
to read the archived inputs.
[Pinned Tomli wheel](https://pypi.org/project/tomli/2.2.1/#files)

```sh
(
  set -eu
  : "${edge_wheels:?Set the wheel directory}"
  edge_wheels=$(CDPATH= cd -P -- "$edge_wheels" && pwd -P) || exit
  (
    cd -- "$edge_wheels" || exit
    shasum -a 256 -c <<'CHECKSUMS'
cb55c73c5f4408779d0cf3eef9f762b9c9f147a77de7b258bef0a5628adc85cc  tomli-2.2.1-py3-none-any.whl
CHECKSUMS
  ) || exit
  edge_evidence=evidence/P0-05-edge-git-notices
  edge_replay=$(mktemp -d) || exit
  python3 -I -B -S -c '
import runpy
import sys

sys.path.insert(0, sys.argv[1])
sys.argv = sys.argv[2:]
runpy.run_path(sys.argv[0], run_name="__main__")
' "$edge_wheels/tomli-2.2.1-py3-none-any.whl" "$edge_evidence/verify-checkouts.py" > "$edge_replay/verification.json"
  cmp "$edge_evidence/verification.json" "$edge_replay/verification.json"
)
```
