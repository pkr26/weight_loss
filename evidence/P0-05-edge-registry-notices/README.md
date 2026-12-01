# Edge crates.io source archive evidence

The verifier reads the approved Rust witness report and pinned Cargo.lock.
It matches the 430 positive crates.io package versions by exact name,
version, source and checksum. Each `.crate` is hashed before its tar
members are inspected in memory. The cache downloader uses the registry
download endpoint and publishes a file in the cache only after its
checksum matches. It preserves existing files and reports failures.
[Witness report](../P0-05-edge-rust-linkage/witnesses.json.gz)
· [Cargo registry format](https://doc.rust-lang.org/cargo/reference/registry-index.html)
· [Observed registry configuration](registry-index-config.json)
· [Archive verifier](crate-notices.py)

The report preserves each package's exact normalized Cargo `license`
expression or `license-file` declaration, and package-provided repository
and VCS metadata when present. It records candidate files by standard
license or notice name at any depth, files within libraries' `licenses` or
`licences` directories, and any explicitly declared license file. The
filename search excludes common source-code suffixes. Every captured
regular candidate has a digest and a reference to raw bytes in the
base64-encoded blob map. Candidate names alone do not define license
terms for an individual compiled path.
[Cargo license fields](https://doc.rust-lang.org/cargo/reference/manifest.html#the-license-and-license-file-fields)
· [Full report](registry-notices.json.gz)

All 430 verified archives supplied license expressions. The scan found
689 notice candidate rows and retained 281 distinct byte sequences.
Fifty-six packages had no regular candidate matching the file rule. Of
those, 54 had publisher VCS metadata for source follow-up. The report's
uncompressed SHA-256 is
`312ee361e392d26abd94d9276fd7487a34db4baa7cc6d857893a0334895cc1d4`.

The report retains archive failures and declarations with unresolved
paths. It lists each witnessed package that had no regular file matching
the candidate rule. Those packages can still contain license text in
source headers or documentation and can be traced to upstream notices.
The 383 registry lock entries without code witnesses remain in the prior
report. Complete membership, image-delivered notices, corresponding source
obligations and publisher signatures remain open.
[Prior source witness scope](../P0-05-edge-rust-linkage/README.md)

## Replay

From the repository root, set `edge_crates` to a writable crate cache and
`edge_wheels` to the directory containing the exact Tomli 2.2.1 wheel.
A populated cache supports offline replay. An empty cache downloads the
pinned artifacts from the crates.io static endpoint. The SHA-256 check
applies to the original compressed archives stored in the cache.
[Pinned Tomli wheel](https://pypi.org/project/tomli/2.2.1/#files)

```sh
(
  set -eu
  : "${edge_crates:?Set the crate cache directory}" "${edge_wheels:?Set the wheel directory}"
  edge_wheels=$(CDPATH= cd -P -- "$edge_wheels" && pwd -P) || exit
  (
    cd -- "$edge_wheels" || exit
    shasum -a 256 -c <<'CHECKSUMS'
cb55c73c5f4408779d0cf3eef9f762b9c9f147a77de7b258bef0a5628adc85cc  tomli-2.2.1-py3-none-any.whl
CHECKSUMS
  ) || exit
  edge_evidence=evidence/P0-05-edge-registry-notices
  edge_registry_python() {
    python3 -I -B -S -c '
import runpy
import sys

sys.path.insert(0, sys.argv[1])
sys.argv = sys.argv[2:]
runpy.run_path(sys.argv[0], run_name="__main__")
' "$edge_wheels/tomli-2.2.1-py3-none-any.whl" "$@"
  }
  edge_registry_python "$edge_evidence/test_crate_notices.py"
  edge_registry_python "$edge_evidence/crate-notices.py" --cache "$edge_crates" --fetch
  edge_replay=$(mktemp -d) || exit
  edge_registry_python "$edge_evidence/crate-notices.py" --cache "$edge_crates" > "$edge_replay/registry-notices.json"
  gzip -dc "$edge_evidence/registry-notices.json.gz" > "$edge_replay/expected.json"
  cmp "$edge_replay/expected.json" "$edge_replay/registry-notices.json"
)
```
