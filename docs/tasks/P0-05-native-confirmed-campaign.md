# P0-05 confirmed native campaign preflight

Enable assertion retesting in the pinned native campaign template.
Generate a fresh plan with this resolved template. Match every source
point to the preceding sealed inventory and verify the plan with the
same resolved configuration. Keep the reviewed two-worker setup, health
checks, exact frozen source comparison, and no-resume behavior.
[Previous sealed run](../../evidence/P0-05-native-current-preflight/terminal/README.md)
· [Pinned launcher](../../evidence/P0-05-native-current-preflight/approved-launcher.sh)

The pinned tool reruns the covering-test selection to confirm a kill.
It keeps the clean baseline sandbox until teardown when retesting is
enabled. Capture its completed baseline result and four code-bearing
executables before teardown, after the first per-test coverage receipt.
Verify that the copied result has every frozen method and only passing
outcomes. Bind the raw result and product paths to the actual baseline
command in the final campaign report. The terminal assertion audit
must still qualify product failures, uncovered points and survivors.
[Confirmation implementation](https://github.com/juntaki/mutantkit/blob/1e345263e36e1658adeed6ae919b7f5875a2601b/Sources/MutationExecution/MutationConfirmationCoordinator.swift#L155-L177)
· [Baseline lifetime](https://github.com/juntaki/mutantkit/blob/1e345263e36e1658adeed6ae919b7f5875a2601b/Sources/MutationExecution/BaselineControlSource.swift#L63-L99)

Independently review and test the same preflight revision before
launch. Use the pinned tool to verify the complete new plan and
replay capture against a fixture built from the previously retained
clean 29-method result. Reject pre-baseline, incomplete, aliased and
unconfirmed inputs. The offline fixture prepares the live run.
