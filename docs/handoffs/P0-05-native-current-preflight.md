# P0-05 current native campaign preflight

The frozen revision is `09b9e5de37f0835110a9fb0eea0b192a9f727c43`. Its
native tree contains 22 build inputs and 29 declared Debug test methods.
The current plan `plan_627a45f4634d7d82` contains 67 points across the
three native mutation sources and skips zero points. It retains all 66
historical candidates. Independent review verified the frozen archive,
extracted build tree, pinned MutantKit 1.3.2 binary, Xcode 27.2 and iOS
27.2 build `24B8117`, and the seed-only config substitution.
[Preflight receipt](../../evidence/P0-05-native-current-preflight/preflight.json) · [Plan verification](../../evidence/P0-05-native-current-preflight/current-plan-verification.json) · [Debug roster](../../evidence/P0-05-native-current-preflight/declared-debug-tests.txt)

The independent tester passed all 29 Debug methods on an owned iPhone
17e simulator running the pinned runtime. The completed roster matched
the frozen source and the four installed executables matched the build.
The tester removed the simulator after collecting the result.
[Independent stock report](../../evidence/P0-05-native-current-preflight/independent-full-stock.json) · [XCTest summary](../../evidence/P0-05-native-current-preflight/independent-full-stock-summary.json)

The first invocation stopped before baseline when one-minute host load
was 25.93 on 15 cores. The second passed that check and then stopped
because the independent stock-test simulator was still booted. The
third used one simulator and stopped before baseline after host load rose
from 18.59 to 35.93 during launch preparation. All three attempts exited
with code 1, produced zero mutant outcomes, and removed their owned seeds.
[First console](../../evidence/P0-05-native-current-preflight/first-host-load.log) · [Second console](../../evidence/P0-05-native-current-preflight/second-simulator-contention.log) · [Third console](../../evidence/P0-05-native-current-preflight/third-after-boot-host-load.log)

The preflight review required a full file comparison after boot and a
clone check immediately before the mutation engine starts. The fourth
launcher retains both safeguards and waits for four consecutive healthy
samples after boot and Settings changes on one owned seed. The actual
MutantKit health guard remains in force. The exact launcher passed seven
independent inert fixtures. The engine then started at 08:55 MST on
December 1 with two worker slots on the owned seed and its new clone.
The original source archive has no Git metadata, and the engine reported
that it would start without checkpoint reuse. At 09:19 MST the runner
advanced from its clean baseline gate into uncached per-test coverage.
Profiling reached 29 of 29 at 09:47 MST. Two Xcode processes then ran
distinct mutation candidates on the two owned simulators. The engine
sealed 67 of 67 on December 1 at 12:49 MST, and cleanup exited zero.
Tier B independently reverified all 67 recorded classifications. The
engine catalogued 61 assertion kills, five survivors and one uncovered
point. The confirmation check remains incomplete, and the exact engine
baseline roster cannot be replayed after sandbox cleanup. No outcomes
are yet admitted for phase scoring. P0-05 and P0-06 remain mandatory
blockers.
[Independent launcher review](../../evidence/P0-05-native-current-preflight/independent-review.json) · [Independent launcher tests](../../evidence/P0-05-native-current-preflight/independent-launcher-fixtures.json) · [Live launch receipt](../../evidence/P0-05-native-current-preflight/launch-console-prefix.log) · [Coverage start](../../evidence/P0-05-native-current-preflight/coverage-start.log) · [Coverage completion](../../evidence/P0-05-native-current-preflight/coverage-complete.log) · [First engine counter](../../evidence/P0-05-native-current-preflight/first-engine-outcome.log) · [Owned simulators](../../evidence/P0-05-native-current-preflight/observed-owned-devices.json) · [Package check](../../evidence/P0-05-native-current-preflight/phase-package-check.json) · [Fresh runbook](../tasks/P0-05-native-campaign.md)

Independent code review and all 28 independent tests passed for the
exact terminal audit helpers. Their cold historical control accounted
for 15 observed and 51 missing points out of 66, and reproduced one
archived XCTest export. Invalid terminal receipts, mismatched sealed
identities, alternate bundle paths and symlinks were rejected. The
helpers opened no evidence from the active campaign and admitted zero
outcomes during their controls.
[Terminal review](../../evidence/P0-05-native-current-preflight/terminal-tools/independent-review.json) · [Terminal tests](../../evidence/P0-05-native-current-preflight/terminal-tools/independent-test.json) · [Historical incomplete control](../../evidence/P0-05-native-current-preflight/terminal-tools/historical-incomplete-control.json)

[Sealed terminal report and independent baseline audit](../../evidence/P0-05-native-current-preflight/terminal/README.md)
