# P0-05 confirmed native campaign preflight

Enable assertion retesting in the pinned native campaign template.
Generate a fresh plan with this resolved template. Match every source
point to the preceding sealed inventory and verify the plan with the
same resolved configuration. Keep the reviewed two-worker setup, health
checks, exact frozen source comparison, and no-resume behavior.
[Previous sealed run](../../evidence/P0-05-native-current-preflight/terminal/README.md)
· [Pinned launcher](../../evidence/P0-05-native-current-preflight/approved-launcher.sh)

The pinned tool reruns the covering-test selection to confirm a kill.
It keeps the baseline sandbox and its pre-test product clone until
teardown when the pristine clone is established. After the first
per-test coverage receipt, capture the completed result from the
original sandbox and the entire pristine products clone. The coverage
build can replace products in the original sandbox. Keep the original
paths for binding to the actual baseline commands and replaying the
engine digest. Verify all frozen methods and the planned simulator
destination. The terminal assertion audit
must still qualify product failures, uncovered points and survivors.
[Confirmation implementation](https://github.com/juntaki/mutantkit/blob/1e345263e36e1658adeed6ae919b7f5875a2601b/Sources/MutationExecution/MutationConfirmationCoordinator.swift#L155-L177)
· [Baseline lifetime](https://github.com/juntaki/mutantkit/blob/1e345263e36e1658adeed6ae919b7f5875a2601b/Sources/MutationExecution/BaselineControlSource.swift#L41-L99)
· [Coverage build](https://github.com/juntaki/mutantkit/blob/1e345263e36e1658adeed6ae919b7f5875a2601b/Sources/AppleBuildAdapters/XcodeBuildAdapter%2BTestSelection.swift#L119-L131)
· [Product digest](https://github.com/juntaki/mutantkit/blob/1e345263e36e1658adeed6ae919b7f5875a2601b/Sources/AppleBuildAdapters/AdapterSupport.swift#L148-L227)

Independently review and test the same preflight revision before
launch. Use the pinned tool to verify the complete new plan and
replay capture against previously retained clean 29-method evidence.
Use distinct pristine and profiled products in the fixture. Reject
pre-baseline, incomplete, aliased and unconfirmed inputs. Recompute
the exact plan from the launcher's detached source copy so a plan with
a different full configuration hash cannot pass. Read the template and
tool pin from the recorded Git commit and require their reviewed digests.
Resolve only the single simulator UUID token in the template.
Compare the detached source to both the frozen archive and its recorded
Git tree. Derive the expected method roster from the exact XCTest source
and compare it with the declared and executed methods.
