# Task Brief: P0-06 host-check quality

## Identity and scope

- Task/work package: P0-06-host-check-quality / P0-06.
- Owner: `/root/security_review`; independent reviewer: LEAD `/root` plus final report audit.
- Baseline: current frozen43-scenario/80,611-assertion suite and all5 compiled model/persistence sources. The first full136 campaign must finish and its report be preserved before harness edits.
- Own `Prototypes/Navigation/Checks/NavigationCheckSuite/`, task/handoff and `evidence/P0-06-host-check-quality/`. Original router, flow/receipt/persistence source, UI, Package.swift, Runner and wrapper remain unchanged. No mutation operators/candidates are excluded.

## Outcome and design

Some expected pure model-result optionals currently throw generic `MissingStudyFixture`, causing correct strict tooling to classify the result as ambiguous fixture/infrastructure rather than an assertion kill. Add a narrowly named `requireExpectedModelValue` helper that records an invariant assertion failure before throwing a dedicated already-recorded sentinel. Both suite loops catch only that sentinel separately; all unknown errors and real fixture/IO failures retain the generic ambiguous classification. Convert known pure navigation/draft/proposal/identity and presentation-pending values. A separate `requireExpectedReceiptRevision` explicitly asserts an expected readable typed store result in tests that require it, rather than throwing a misleading fixture sentinel for the model's `.unavailable` value. Actual throwing URL/JSON/Data/OS setup and unknown exceptions remain generic/ambiguous; no blanket reclassification.

Add two behavior scenarios exposed by surviving mutants:

1. A clean accepted preview starts with no review flag; crossing the fixed disruption expiry marks it for review exactly once without rewriting its accepted choice/history. Crossing with no declared disruption does not increment revision. Same-day/repeated/post-expiry advances never duplicate the increment.
2. Reselecting the current experience/detail while an illustrative card and retained dirty draft exist returns applied without redundant review or loss. An actual detail change still requires explicit review; cancellation preserves the original preference/draft/card.

Also exercise the actual Foundation port's nonmissing error branch: create an owned temporary child file, remove search permission from its parent, observe a genuine nonmissing CocoaError directly, then require store `.unavailable`, restore permissions and clean up. If permissions are bypassed/unsupported the fixture is unavailable and the baseline must not pass. This detects permission errors incorrectly treated as absent receipts, without injecting a substitute port that skips the branch.

These are missing behavior invariants, not tests keyed to mutant implementation IDs. Preserve43 existing scenarios/expectations and add3 for46 total; no production behavior or clinical policy changes. Qualify the error taxonomy in external copied packages using an actual model guard fault and an actual foreign missing-file IO exception; do not add production diagnostic switches or helper-mirroring tests.

## Verification, freeze and limits

Do not edit suite source until LEAD explicitly releases the ongoing136-point freeze. Then run the full actual async CLI, pinned formatting and plan validation; record exact source/test hashes and independent review. Run all136 points again with the corrected harness, preserving all outcomes and strict-above95% threshold. Timeouts/runtime/invalid/infrastructure outcomes never become assertion kills merely because the process fails. Earlier campaign results stay unchanged as diagnostics.

The compiled host subset is not full SwiftUI/native/P0 scope. Native test source is prepared but all native/process/VoiceOver/participant acceptance remains not_run. P0/P1–P8 phase gate cannot advance from this component score. No schema, store, account, consent, health data, production action or migration changes.
