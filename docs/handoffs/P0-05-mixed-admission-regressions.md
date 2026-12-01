# P0-05 mixed mutation admission regressions

Independent code reviewer `/root/execution_review` and independent tester
`/root/native_audit` gave green verdicts on
`c5f1846dcb90395b30cea0c08b124fd252e1dcbd`. Review checked that each of 28
negative probes reports only its intended blocker. The valid browser survivor
case remains admitted at 40 of 41 pooled kills in its synthetic fixture.

The independent tester ran the complete 233-candidate Python AST inventory
for `scripts/phase_gate.py` from a fresh archive of the reviewed revision.
All 233 candidates were behavioral kills, including the 16 previously
surviving gate points. The 63-test unmodified baseline and every mutant
receipt had matching test counts, with zero skips and fixture failures.
The ordinary suite passed all 238 tests. The completed suite produced the
expected `OK` summary before the tester's display wrapper hit a reserved zsh
variable. The separate mutation process exited 0 and its full report passed
component admission.
[Raw results](../../evidence/P0-05-mixed-admission-regressions/results.json)
[Independent verification](../../evidence/P0-05-mixed-admission-regressions/independent-test.json)

This component changes synthetic regression tests only. Preserve the raw
prior survivors with their original inputs. The combined P0 campaign still
needs current evidence for every component and independent approval.
