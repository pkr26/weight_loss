# Native full-suite fallback preflight

`prepare.py` checks all 22 frozen Git files, the 29 named XCTest methods and
the Debug scheme's one enabled test target. It consumes the exact sealed
67-point parent report and reruns the pinned planner under the resolved
fallback configuration. The scoped output uses MutantKit's subset rules to
retain the new full plan identity and derive the distinct eight-point work
unit. The report lists each unchanged original outcome.
[Current selection](selection.json) · [Fresh full plan](full-plan.json.gz) ·
[Fallback work unit](fallback-plan.json) · [Resolved YAML](mutantkit.yml)

The expected pinned warning records the absence of an explicit test target.
The checked Debug scheme defines the sole target and no test selectors.
The selector binds the reviewed YAML template before validating the rendered
configuration. It publishes the projected plan after both verifier checks pass.
No fallback mutation
or runtime assertion is admitted by this preflight.
[Task acceptance](../../docs/tasks/P0-05-native-full-suite-fallback.md)

## Launch and live stock capture

Read-only `bash launch.sh CAMPAIGN --check` validates the paired plan and
the named owned simulator without booting. For the authorized fallback,
copy the approved launcher into `CAMPAIGN/launch.sh`, then run
`bash CAMPAIGN/launch.sh CAMPAIGN`. The launcher checks again, waits for
host readiness, and checks the exact runtime inputs once more before the
engine starts. It attempts baseline capture after the first candidate
finishes. The capture checks the exact active process, complete progress
lines, detached source, raw XCTest roster and pristine product tree.
The wrapper retains the engine exit and capture disposition in separate
receipts.
[Launch check](launch-preflight/check.json) · [Cold smoke scope](launch-preflight/cold-capture.json) ·
[Launch and capture acceptance](../../docs/tasks/P0-05-native-fallback-launch.md)

## Terminal evidence

The closed fallback ran all eight points and bound its stock test
passes to the pristine product digest. The packet preserves each
earlier outcome alongside its new result and leaves the whole-phase
score unset.
[Terminal packet](terminal/README.md)
