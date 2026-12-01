# P0-05 current native campaign preflight

The frozen revision is `09b9e5de37f0835110a9fb0eea0b192a9f727c43`. Its
native tree contains 22 build inputs and 29 declared Debug test methods.
The current plan `plan_701deb3e56df4b50` contains 67 points across the
three native mutation sources and skips zero points. It retains all 66
historical candidates. Independent review verified the frozen archive,
extracted build tree, pinned MutantKit 1.3.2 binary, Xcode 27.2 and iOS
27.2 build `24B8117`, and the seed-only config substitution.
[Preflight receipt](../../evidence/P0-05-native-current-preflight/preflight.json) · [Plan verification](../../evidence/P0-05-native-current-preflight/current-plan-verification.json) · [Debug roster](../../evidence/P0-05-native-current-preflight/declared-debug-tests.txt)

The first invocation stopped before baseline when one-minute host load
was 25.93 on 15 cores. The second passed that check and then stopped
because the independent stock-test simulator was still booted. Both
exited with code 1, had no result file or mutant outcomes, and removed
their owned seeds. The approved launcher now runs after the independent
stock simulator closes. The third attempt has a separate owned seed
and retains the same health guard and complete inventory.
[First console](../../evidence/P0-05-native-current-preflight/first-host-load.log) · [Second console](../../evidence/P0-05-native-current-preflight/second-simulator-contention.log) · [Fresh runbook](../tasks/P0-05-native-campaign.md)

The preflight review required a full file comparison after boot and a
clone check immediately before the mutation engine starts. The approved
launcher verifies both. The full independent stock suite, complete
campaign, assertion provenance and phase score remain pending at this
checkpoint.
[Altered XCTest control](../../evidence/P0-05-native-current-preflight/full-tree-negative-control.txt)
