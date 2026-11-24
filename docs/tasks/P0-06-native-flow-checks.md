# Task Brief: P0-06 native flow checks

## Identity and scope

- Task/work package: P0-06-native-flow-checks / P0-06.
- Owner: `/root/security_review`; independent reviewer: LEAD `/root`.
- Baseline: frozen43-scenario source/check hashes in `evidence/P0-06-study-choice-restoration/source-hashes.json` and generated prototype project. Existing3 native route smoke tests are source-only and not_run.
- Own only `Prototypes/Navigation/NativeUITests/NavigationStudyUITests.swift`, this task, `docs/handoffs/P0-06-native-flow-checks.md` and `evidence/P0-06-native-flow-checks/`. No model, package, compiled CLI harness, UI or generated-project edits; ongoing mutation source freeze remains intact.

## Outcome and contract

Prepare executable native UI test source for P0-NAV-03/04/05/06 using the actual visible synthetic controls/IDs and current provisional layout. Preserve the3 existing navigation checks. Add explicit-review/edit-cancel/stale/decline, future-effective/expiry, durable dismissal with real app termination/relaunch, voluntary preference/unknown-eligibility/draft/End and missing-vs-zero/queued status checks. These contribute to Q-UX-01/Q-PLAN-03/Q-COACH-01/03/Q-ONB-05/Q-DATA-09; no full QA case is passed by source preparation.

Tests reset the study-only receipt through the visible UI before/after relevant cases, without production launch arguments, bypasses, private state injection or filesystem access from the test. Bounded existence/predicate waits and scrolling must precede interaction with offscreen controls. Selectors use current accessibility IDs and exact original English fixture labels; runtime mapping still needs native verification. Test failures/cleanup failures must remain assertions, not silently skipped cases.

## Verification and limits

Parse test source, run pinned formatting and plan validation, cross-check selectors/source hashes and record all authored tests as not_run. Full Xcode/iOS XCTest resources remain absent, so no native semantic compile, actual launch/relaunch/UI/VoiceOver/user findings or UI mutation kills are claimed. Root independently reviews the source. Current compiled model/persistence mutation campaign remains separate; P0 and P1–P8 stay gated by D033.

No product API/schema/migration, health data, production record or external action changes. All typed draft text and UI operations are synthetic. Native test execution uses only the dedicated prototype target once its runtime is available.
