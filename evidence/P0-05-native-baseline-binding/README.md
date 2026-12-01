# Terminal native baseline binding

Run on the canonical campaign directory after all evidence writers
have exited. The capture should be in `baseline-retained/baseline`.
The verifier requires the completed launcher receipts, the sealed
run manifest, exact plan and captured baseline artifacts.

```sh
set -eu
: "${campaign:?Set the finished campaign directory}"
: "${mutantkit_source:?Set the pinned MutantKit source archive}"
mutantkit="$HOME/Library/Caches/weight-loss-dev-tools/mutantkit/1.3.2/unpacked/mutantkit-macos-arm64/mutantkit"
python3 -B evidence/P0-05-native-baseline-binding/bind-terminal-baseline.py \
  --run "$campaign" --source-archive "$mutantkit_source" \
  --mutantkit "$mutantkit" \
  > "$campaign/baseline-binding.json"
```

Use a fresh report path. On success the report binds the baseline
to the clean product digest and explicitly records zero admitted
mutants. An invalid, unavailable or changed baseline returns exit
2 and an error on standard error. Apply the separate terminal
reconciliation to mutation candidates.
[Product source and replay](../P0-05-native-product-digest/README.md)
· [Campaign runbook](../../docs/tasks/P0-05-native-campaign.md)
