# Native product digest replay

The verifier compiles the original MutantKit 1.3.2 Mach-O,
product-discovery and SHA-256 code from the pinned source archive.
The Swift entry point supplies the captured clean products and the
original workspace path. The engine hashes selected Mach-O code and
linkage. The capture independently preserves whole-file digests for
every retained product, including the nested XCTest, signatures,
resources and the xctestrun plist.
[Upstream source archive](https://codeload.github.com/juntaki/mutantkit/tar.gz/1e345263e36e1658adeed6ae919b7f5875a2601b)
· [License](../P0-05-swift-mutation-tool/LICENSE.txt)
· [Capture preflight](../../docs/tasks/P0-05-native-confirmed-campaign.md)

Run from the repository root with `mutantkit_source` pointing to the
pinned archive. Set `campaign` to the canonical directory of the
finished runner. Check the capture's original workspace, result and
xctestrun paths against the engine's baseline commands, and match the
capture's frozen inputs to the run before using the digest verdict.

```sh
set -eu
: "${mutantkit_source:?Set the pinned MutantKit source archive}"
: "${campaign:?Set the finished campaign directory}"
expected=$(jq -er '.baseline.buildProductHash' "$campaign/results.json")
python3 -B evidence/P0-05-native-product-digest/replay-product-digest.py \
  --capture "$campaign/baseline-retained/baseline" \
  --source-archive "$mutantkit_source" --expected "$expected" \
  > "$campaign/baseline-product-digest.json"
```

A digest mismatch retains the computed value and returns exit 1.
Use a fresh output path. Malformed or changed inputs return exit 2
with an error on standard error. The shell redirect can leave an
empty result file.
The `--expected` input can be omitted for a cold fixture. That
report records a null match verdict.
