# P0-05 native adaptation baseline

The complete native campaign started on revision `f90f0e2` and halted at
the clean baseline. The build succeeded and 25 of the 26 native tests
passed. The adaptation review test failed. The report contains zero
candidate observations and no score.
[Terminal campaign report](../../evidence/P0-05-native-adaptation-baseline/failed-campaign.json)

Replay the two adaptation tests in their normal order on an owned iPhone
17e simulator using the frozen Debug build and XCTest coverage. Use an
explicit result bundle outside the tool sandbox and collect it after
Xcode exits. The replay reproduced the failing method and retained its
accessibility hierarchy. Shift had about a point of overlap with the
scroll viewport and XCTest's tap left the preview unchanged. The actual
state after Accept was `Accepted for this study only`.
[Failed replay](../../evidence/P0-05-native-adaptation-baseline/replay-before-fix.json)
· [Geometry](../../evidence/P0-05-native-adaptation-baseline/replay-before-fix-hierarchy.txt)

Require the Shift and Accept actions to be inside the unobstructed scroll
viewport. Assert the stale preview after Shift and before attempting
Accept. Keep the existing canceled edit, attempted stale acceptance,
rejection and decline assertions.

Run both adaptation tests on the revised source and verify all 26 clean
tests from the same final revision with a durable result bundle. A separate
reviewer and tester record their verdicts for that revision. Restart the
complete mutation campaign only after the clean suite passes.
