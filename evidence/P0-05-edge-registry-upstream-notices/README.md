# Upstream notices for Edge registry archive gaps

The source packet accounts for all 56 packages retained by the reviewed
registry report. It captures 32 repository and revision groups. Thirty
have an available commit and a verified root tree. The verifier rebuilds
the retained tree objects and checks each fetched manifest and notice
against its named Git blob before reading its contents.
[Reviewed registry archive evidence](../P0-05-edge-registry-notices/README.md)
· [Source packet](source-packet.json.gz) · [Verifier](verify-upstream.py)
· [Verification report](verification.json)

The source manifests of 52 packages match the published versions and
license expressions. The report captures notice candidates for 41
packages and finds none by the matching rule in the checked package and
ancestor directories for 11 others. It preserves four packages whose
two exact SWC revisions failed publisher API and Git fetch checks.
The report retains checked ancestors, unproven paths and Git-proven
notice names whose bytes were unavailable.
Inline marker results identify paths, matched line numbers and a digest
for the first 32 lines of each selected Rust or README file. These
markers leave the scope of terms and any full notice text open.
[Source capture and attempted paths](source-packet.json.gz)

The three packages with incomplete publisher provenance have separate
archive-to-tree comparisons. The `aead-gcm-stream` README identifies a
repository with its packaged revision, and nine overlapping files match.
The `fqdn` and `fxhash` candidate historical revisions match eight and
five archived files, respectively. The report preserves archive-only and
tree-only paths. The checked directories for these three packages have no
standalone candidate. The `fxhash` lineage has an inline Rust Project
attribution.
[aead-gcm-stream revision](https://github.com/littledivy/aead-gcm-stream/commit/2737345ddbccd5b3e1ae41060b136cfc3e0cb610)
· [fqdn candidate revision](https://github.com/Orange-OpenSource/fqdn/commit/8eb5312f579ef2828aa1311053bfe9c492c6e6c6)
· [fxhash candidate revision](https://github.com/cbreeden/fxhash/commit/537570af68de22d2f4bbdd5bee5d6e07268e6f42)

The publisher Git metadata and content comparisons support specific
source candidates. Complete source-to-binary correspondence, notice
delivery in the image, complete nested attribution and publisher
signatures remain open. The source packet includes the provider paths,
Git object identities and retained bytes for an offline replay.

## Replay

From the repository root, set `edge_crates` to the cache from the registry
archive component and `edge_wheels` to the Tomli 2.2.1 wheel directory.
The following command checks that wheel and replays the archived report.
[Registry cache setup](../P0-05-edge-registry-notices/README.md)
· [Pinned Tomli wheel](https://pypi.org/project/tomli/2.2.1/#files)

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
  edge_evidence=evidence/P0-05-edge-registry-upstream-notices
  edge_replay=$(mktemp -d) || exit
  edge_upstream_python() {
    python3 -I -B -S -c '
import runpy
import sys

sys.path.insert(0, sys.argv[1])
sys.argv = sys.argv[2:]
runpy.run_path(sys.argv[0], run_name="__main__")
' "$edge_wheels/tomli-2.2.1-py3-none-any.whl" "$@"
  }
  edge_upstream_python "$edge_evidence/test_upstream_notices.py"
  edge_upstream_python "$edge_evidence/verify-upstream.py" \
    --crate-cache "$edge_crates" > "$edge_replay/verification.json"
  cmp "$edge_evidence/verification.json" "$edge_replay/verification.json"
)
```
