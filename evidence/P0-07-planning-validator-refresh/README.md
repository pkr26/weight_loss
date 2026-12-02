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
or incomplete unittest receipts.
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

## Completed campaign

The observed campaign ran on frozen commit
`f545bbf738dd61a0dfce367e25e582b22c649f91`. The freeze binds 4,627 Git
files, 420 directories and 428 content inputs. The ordinary baseline
and the campaign baseline each passed all 63 tests. The campaign used
two workers and a 180-second per-candidate timeout. The wrapper exited
successfully with empty stderr.
[Freeze](completed/freeze.json) · [Git inventory](completed/git-ls-tree.z) ·
[Ordinary baseline](completed/ordinary.stderr) · [Observed baseline](completed/baseline.json) ·
[Campaign stdout](completed/campaign.stdout) · [Artifact hashes](completed/SHA256SUMS)

All 170 candidates ran. The component recorded 169 kills, one survivor,
and zero infrastructure errors, invalid candidates or timeouts. A named
assertion failed for 167 kills. The other two altered the validator's
handling of deliberately invalid roadmap definitions and produced
named test errors. The survivor `point-744-single` changes the default
of `check_dag(optional=False)` to `True`.
[Raw results](completed/mutations.json) · [Per-candidate attribution](completed/classification-audit.json)

The archive includes the original transcript and receipt for each
candidate and the baseline. Its 342 files have individual hashes and
byte counts. The component kill rate is 99.41%. This packet leaves the
whole-phase score and approval unset.
[Transcripts](completed/observations.tar.gz) · [Transcript inventory](completed/transcript-inventory.json)

Independent code review and testing were both green on the exact
evidence revision `75dbff12549b6312c2373bcdb7b431df5b8f4d75`.
The tester also replayed the ordinary baseline on the frozen source
and passed 63 of 63 tests. The archive contains all 171 child command
receipts. The outer launcher command was observed during execution.
[Completed campaign review](completed-independent-review.json) ·
[Completed campaign test](completed-independent-test.json)
