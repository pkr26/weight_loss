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

## Recorder verification

The preflight verified 4,599 Git paths and 426 exact inputs. The
recorder uses the committed source bytes and checks the complete
candidate inventory, original receipts and output. It preserves
timeouts and infrastructure classifications, including malformed
or incomplete unittest receipts. The full campaign awaits execution.
[Preflight freeze](preflight-freeze.json) · [Focused smoke checks](observer-smoke.json)

Independent code review and testing were green on
`8d7bcb7c4544b972b4cfeff70db3254f01820b06`. The tester passed 22
positive checks and 34 negative controls. Earlier findings remain
archived.
[Final review](independent-review.json) · [Final test](independent-test.json) ·
[Initial review](initial-review.json) · [Initial test](initial-test.json) ·
[Inventory review](inventory-review.json) · [Runner source test](runner-source-test.json) ·
[Candidate identity test](candidate-identity-test.json) ·
[Incomplete receipt review](incomplete-receipt-review.json) ·
[Incomplete receipt test](incomplete-receipt-test.json)
