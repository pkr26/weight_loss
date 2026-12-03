# P0-05 known-zero assertion replay

The focused Debug XCTest selects Explicit known zero in the native picker
and ends at the recorded-zero explanation assertion. The broader stock test
still covers Pending, Acknowledged and other data states.
[Focused test](../../Prototypes/Navigation/NativeUITests/NavigationStudyUITests.swift#L714)

On `347dadf89470b6d859da4bbea51583b31f4bef03`, Xcode 27.2 build 27B52 and
the iPhone 17e iOS 27.2 simulator reproduced the approved 67-candidate
inventory. Both stock tests passed. Both selected mutations failed once per
attempt at the same assertion, with caller line 723 and helper line 1238.
The primary and repeat used identical built products for each candidate.
The raw bundles are retained locally in `raw`. Git retains their digests,
extracted results and tied product manifests.
[Implementation checks](../../evidence/P0-05-known-zero-assertion-replay/implementation-checks.json)
· [Raw digests](../../evidence/P0-05-known-zero-assertion-replay/raw-bundle-digests.json)
· [Extracted results](../../evidence/P0-05-known-zero-assertion-replay/projections.tar.gz)

The first pilot passed its two tests. The result extractor needed the full
XCTest URL to read an individual test's details. A later attempt timed out
while the simulator initialized accessibility and launched zero test cases.
The replay retains and retries that specific pre-test fault once. The final
run needed no retry. The owned simulator was removed after the final run.
[Selector pilot](../../evidence/P0-05-known-zero-assertion-replay/pilot.json)
· [Accessibility timeout](../../evidence/P0-05-known-zero-assertion-replay/ax-init-attempt.json)

The independent code reviewer approved the same revision and re-extracted
all four failed assertions from the raw bundles. The independent tester's
raw audit reproduced both source splices, both stock results and the sole
assertion from each mutant run. Four altered-evidence probes were rejected.
The tester also rebuilt from a clean checkout and passed the focused stock
test on a separate iPhone 17e simulator, then removed it. The simulator
reported a migration warning during boot and XCTest completed without retry.
[Code review](../../evidence/P0-05-known-zero-assertion-replay/independent-review.json)
· [Independent test](../../evidence/P0-05-known-zero-assertion-replay/independent-test.json)
· [Fresh stock result](../../evidence/P0-05-known-zero-assertion-replay/independent/fresh-stock-analysis.json)

Use the [replay command](../../evidence/P0-05-known-zero-assertion-replay/replay.sh)
on the pinned toolchain and pass its printed scratch directory to the
[verifier](../../evidence/P0-05-known-zero-assertion-replay/verify.py) with
`/usr/bin/python3 -I -B`. The verifier reconciles the live run; the raw
digests preserve the exact bundle identities for later re-extraction.

The corrections affect synthetic tests and evidence only. There is no data
migration. The remaining native inventory and the complete mixed P0 mutation
gate still require phase admission. P0 dependency notice and simulator work
can proceed under the existing phase sequence after paired verification.
[Execution sequence](../phase-execution.md)
