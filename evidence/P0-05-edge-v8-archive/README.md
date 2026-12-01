# Edge V8 archive correspondence

The pinned Edge Cargo configuration uses the Supabase Rusty V8 release
mirror, and its Cargo lock selects `v8` 130.0.7 from commit
`57d783ad71294f2677394e2aaf2db1ae162c16d0`. The Rusty V8 build script
configures static linkage and derives the default prebuilt archive URL
from the mirror, package version, target and profile. The published ARM64
asset's compressed SHA-256 matches the downloaded bytes. The release is
marked manual and the checked-in CI publish condition names the denoland
repository. The actual manual build invocation remains unverified.
[Publication record](publication.json)
· [Edge Cargo mirror](https://github.com/supabase/edge-runtime/blob/db47af5264be7a6e649d9488cc4f3f0da16ff875/.cargo/config.toml)
· [Rusty V8 build script](https://github.com/supabase/rusty_v8/blob/57d783ad71294f2677394e2aaf2db1ae162c16d0/build.rs#L409-L424)
· [Release metadata](https://api.github.com/repos/supabase/rusty_v8/releases/tags/v130.0.7)
· [CI publish condition](https://github.com/supabase/rusty_v8/blob/57d783ad71294f2677394e2aaf2db1ae162c16d0/.github/workflows/ci.yml#L200-L233)

The comparator scanned all 1,811 AArch64 archive objects. It found 4,779
exact same-name function matches from 547 distinct objects at 4,687
distinct linked addresses. The report includes 3,028 ambiguous archive
names, 10,549 short functions and 43,418 functions in archive sections
with relocations. Together the results account for all 61,774 common
function names. Each accepted row records the archive member payload
offset in the uncompressed archive, offset and size in the object, linked
virtual address and file offset, and machine-code SHA-256. Every compared
range is aligned and limited to executable bytes. Function aliases can
share an address.
[Comparator](compare-v8-code.py) · [Full match report](matches.json.gz)

This establishes code correspondence between the archive and the Edge
executable. The whole link map, actual origin of every linked object,
remaining native and third-party license notices, corresponding sources,
and publisher signatures remain open. The uncompressed match report has
SHA-256 `28fb7fa386c1677b819820015e32127fd07a09e665a6d15a482b11fddb97661b`.
[Locked Edge ELF](../P0-05-edge-elf-dependencies/closure.json)
· [Pinned V8 tree](https://github.com/nyannyacha/v8/tree/44f1318d97f3588f3e5900b4896765cb51d4d757)

## Replay

From the repository root, set `edge_elf` to the extracted Edge executable,
`edge_v8_archive` to the published gzip archive and `edge_wheels` to the
directory containing the pinned pyelftools wheel. The comparator checks
both binary inputs before inspection. The replay checks and loads the
wheel from one physical path.
[Pinned wheel](https://pypi.org/project/pyelftools/0.32/#files)

```sh
(
  set -eu
  : "${edge_elf:?Set the executable path}" "${edge_v8_archive:?Set the gzip archive path}"
  : "${edge_wheels:?Set the wheel directory}"
  edge_wheels=$(CDPATH= cd -P -- "$edge_wheels" && pwd -P) || exit
  (
    cd -- "$edge_wheels" || exit
    shasum -a 256 -c <<'CHECKSUMS'
013df952a006db5e138b1edf6d8a68ecc50630adbd0d83a2d41e7f846163d738  pyelftools-0.32-py3-none-any.whl
CHECKSUMS
  ) || exit
  edge_replay=$(mktemp -d) || exit
  edge_evidence=evidence/P0-05-edge-v8-archive
  python3 -I -B -S -c '
import runpy
import sys

sys.path.insert(0, sys.argv[1])
sys.argv = sys.argv[2:]
runpy.run_path(sys.argv[0], run_name="__main__")
' "$edge_wheels/pyelftools-0.32-py3-none-any.whl" "$edge_evidence/compare-v8-code.py" \
    --executable "$edge_elf" --archive "$edge_v8_archive" > "$edge_replay/matches.json"
  gzip -dc "$edge_evidence/matches.json.gz" > "$edge_replay/expected.json"
  cmp "$edge_replay/expected.json" "$edge_replay/matches.json"
)
```
