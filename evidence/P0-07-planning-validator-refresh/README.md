# Frozen planning validator refresh

The campaign uses the exact Git snapshot specified by the freeze
receipt and the existing 170-point plan. The frozen file inventory
also covers the paths that the validator checks for existence.
[Task acceptance](../../docs/tasks/P0-07-planning-validator-refresh.md)

The recorder invokes the unchanged frozen runner and retains the full
merged stdout and stderr for the baseline and each candidate. It also
retains the unittest process's original receipt bytes in base64
alongside the command, workspace, exit code and output digest.
The full logs support independent inspection for nested subprocess
timeouts, setup failures and other infrastructure errors. The runner's
raw classifications remain available for comparison.

Use the frozen project, source repository, exact frozen revision,
freeze receipt and a fresh output path.

```sh
python3 -B evidence/P0-07-planning-validator-refresh/observe-campaign.py \
  --root "$frozen_project" --repository "$source_repository" --revision "$frozen_revision" \
  --freeze "$frozen_receipt" --output "$validator_run"
```

This evidence covers planning validation for the frozen inputs. The
whole-phase approval is tracked separately.
