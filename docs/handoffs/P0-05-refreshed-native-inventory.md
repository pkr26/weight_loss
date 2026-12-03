# P0-05 refreshed native mutation inventory

MutantKit 1.3.2 was restored in an isolated scratch directory on the current
Mac. The downloaded ARM64 archive and executable matched both locked digests
before use. Xcode 27.2 build 27B52 verified the selected iOS 27.2 simulator
configuration. The preflight used one worker and an initially shut down,
owned iPhone 17e seed. That seed was deleted after verification.
[Preflight receipt](../../evidence/P0-05-refreshed-native-inventory/preflight.json)

The new plan contains all 67 ordered candidates across the same three Swift
application source files and six operators, with zero discovery skips. Its
point objects are identical to the archived prior plan. The freeze includes
all 22 prototype files and the 29 named Debug methods, including the current
large-display XCTest changes.
[Plan](../../evidence/P0-05-refreshed-native-inventory/plan.json)
· [Verification](../../evidence/P0-05-refreshed-native-inventory/plan-verification.json)

Changing a source file made MutantKit reject the source binding. Its verifier
still accepted a changed worker count. The separate snapshot checksum rejected
the altered resolved configuration. A new campaign needs a fresh owned seed
and must bind that resolved configuration and its full test input tree before
launch. There were zero baseline or mutant executions in this preflight.
The earlier frozen reports retain their original scope and the whole-phase
score remains unset.
[Controls](../../evidence/P0-05-refreshed-native-inventory/negative-controls.json)
· [Campaign runbook](../tasks/P0-05-native-campaign.md)
