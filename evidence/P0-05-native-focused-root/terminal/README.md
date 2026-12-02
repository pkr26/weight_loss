# Focused root focus result

The pinned engine completed the one-point focused run on the unchanged
`20575840daedb99fd160d3f7749888261ead332a` native tree. All four test
commands selected the existing root-focus method. The stock baseline
passed, the mutant and identical mutant repeat failed that method,
and the pristine control passed. Engine and owned-device cleanup
exited successfully. All 19 terminal verifier checks passed and Tier B
rederived the single outcome from its sealed observation.
[Exact result](results.json) · [Sealed observation](sealed-observations.tar.gz) ·
[Terminal verifier](terminal-verification.json) · [Reconciliation](terminal-reconciliation.json)

The primary result contains three explicit failures. The chooser
released root focus after closing, the editor/review release sequence
differed, and the post-End suffix recorded a release before its final
Today End request.
The source mutation inverts the sheet-presence callback at line 247.
The assertions establish recorded focus requests at the shared root
binding. Physical assistive focus remains pending at P10-03.
[Raw assertion exports](assertion-exports.tar.gz) · [Frozen source and raw custody](custody.json)

The automatic stock capture failed because macOS resolved the
Xcode executable to its developer-directory path. The engine still
completed its tests. The launcher returned 1 because capture failed,
and owned cleanup returned 0. An operator recovery used the existing
reviewed helpers to preserve the completed stock bundle and pristine
products before teardown. Its 38 raw result files and 29 product files
were checked before and after copying. The pristine product replay
matches the engine baseline digest. The capture process matcher now
accepts both exact Xcode executable paths.
[Automatic failure](capture.stderr) · [Capture exit](capture-exit.txt) ·
[Observed wrapper exit](observed-wrapper-exit.txt) · [Recovered stock receipt](stock-capture.json) ·
[Stock result](stock-summary.json) · [Product digest binding](stock-product-binding.json)

The original operator process snapshot recorded the direct child as
defunct. The host transcript captured the resolved executable earlier
in the run. The archived stock result, product hashes and subsequent
independent driver-path checks support the recovery and diagnosis.

The executed launcher and capture source remain archived with this
packet. The primary XCResult and recovered stock files remain in the
closed local run identified by custody. Repeat and pristine control
are sealed command and result observations. Earlier infrastructure
and flaky outcomes remain in their original packets. This packet
supplies zero whole-phase admissions and leaves the phase score unset.
[Executed launcher](launch.sh) · [Executed capture source](invoked-capture.py) ·
[Packet hashes](SHA256SUMS) · [Runbook](../../../docs/tasks/P0-05-native-focused-root.md)

Independent code review and testing were both green on exact revision
`3c8cf17f45c96802090ff43c0b297f22068b9913`. The tester verified all
68 primary result files, 38 recovered stock files and 29 pristine
products, and independently replayed the four terminal checks.
Both checks preserve the automatic failure and operator recovery.
[Final review](independent-review.json) · [Final test](independent-test.json) ·
[Initial review](initial-review.json) · [Initial test](initial-test.json) ·
[Mutant focus traces](primary-text) · [Stock focus traces](stock-text)
