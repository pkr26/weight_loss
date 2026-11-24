# Task Handoff: P0-06 host-check quality

## Identity and result

- Task/work package: P0-06-host-check-quality / P0-06.
- Owner: `/root/security_review`; independent reviewer: LEAD `/root`; full mutation runner: `/root/contract_baseline`.
- Result: harness diagnostics and3 missing behavior cases implemented;46 scenarios/80,644 assertions/0 failures. Fresh full136 campaign pending; no phase acceptance.
- Baseline: first frozen43-scenario136-point run remains unchanged at100 assertion kills,32 ambiguous nonkills and4 survivors (73.5294118%). No source/operator exclusions or retrospective reclassification.
- Requirement contribution: host preparation for P0-NAV-03/05/06 and D033 trustworthy mutation evidence. No native/product/clinical requirement completed.

## Changes

Only the3 files under [NavigationCheckSuite](../../Prototypes/Navigation/Checks/NavigationCheckSuite/NavigationCheckSuite.swift) changed. Five compiled model/persistence sources, Package.swift, Runner and XCTest wrapper retain preceding hashes. Root's separate UI-only wording correction appears in the current manifest but changes none of those5 compiled sources.

`requireExpectedModelValue` records one failed invariant assertion and throws a dedicated already-recorded sentinel. Both loops catch only that sentinel without a duplicate failure. Expected-valid layout construction catches only `ProvisionalLayout.Invalid` and uses the same invariant path; negative-input tests continue invoking the initializer directly. Required readable typed receipt results and pure presentation-pending outputs are explicit semantic assertions. Foreign URL/JSON/Data/OS errors and actual fixture failures still reach the generic unavailable/ambiguous path. No blanket `catch` converts foreign exceptions to kills.

Three added behavior scenarios preserve the original43:

1. A clean accepted preview gains a review flag once at declared-window expiry. No-disruption and repeated/same/post-expiry advances do not increment revision; accepted choice/history remain intact.
2. Reselecting the current experience/detail with an active sample card and retained dirty draft does not open redundant review. A real detail change still requires review; cancellation/confirmation preserve the router draft/card and do not grant eligibility.
3. An actual owned temporary child file becomes inaccessible after its parent mode is set to000. Direct Foundation metadata access must first demonstrate a genuine nonmissing CocoaError; then the real receipt port must return unavailable rather than absent. Permissions are restored for cleanup. Unsupported/bypassed denial fails as fixture-unavailable instead of passing silently.

## Verification evidence

All files below are in `evidence/P0-06-host-check-quality/`.

| Command or review | Environment and fixtures | Actual result | Evidence |
| --- | --- | --- | --- |
| Actual async `NavigationChecks` command in frozen manifest | Swift6.4/CLT/macOS27 arm64; real temp files and all original model checks |46 scenarios,80,644 assertions,0 failures; actual nonmissing denial CocoaError257 observed | `navigation-checks.txt`, `source-hashes.json` |
| Pinned SwiftFormat0.64.7 lint on3 suite files | Same cached verified binary | Exit0;0/3 files require formatting | `format-lint.txt` |
| Copied-package actual Settings-enable guard fault | Original source untouched; guard inverted only in external copy | Exit1;51 completed assertion failures; no generic fixture marker; clean assertion candidate | `diagnostic-model-fault.txt`, `diagnostic-controls.json` |
| Copied-harness actual foreign IO exception | External copy adds a real `Data(contentsOf:)` read of an absent task-owned path | Exit1;1 generic fixture failure; remains infrastructure/nonkill | `diagnostic-foreign-fault.txt`, `diagnostic-controls.json` |
| First136 report/receipt audit without rerun | All declared/materialized/raw/logged/receipted IDs and actual compiled binary |136 unique IDs/hashes/activation keys verified;100/32/4 score retained, threshold failed | `initial136-review.json`, `ambiguity-cause-audit.json` |
| Documentation validation | Current task/handoff/plan | Actual result retained | `plan-validation.txt` |
| Independent review and new full136 campaign | Frozen46-scenario manifest | Separate results pending; earlier results not adopted | Root/contract outputs |

The two diagnostic controls qualify error separation; they are not a mutation score. The initial generic output erased underlying error types, so the32-entry cause audit lists source-site followups without inventing historical stack traces. All32 remain nonkills in the original run. The fresh campaign must establish new outcomes from actual execution.

## Remaining risks and blockers

- Fresh full136 compiled-subset mutation must complete with strict-above95% clean evidence. Runtime/timeout/invalid/infrastructure outcomes remain nonkills; survivors remain in denominator. No exclusions were added.
- The permission fixture is environment-dependent and deliberately fails the baseline if its denial cannot be established. It proves the actual host Foundation catch path, not iOS protection/lock/backup behavior.
- Native SwiftUI/iOS/process/UI/accessibility/user acceptance and current source-backed tab placement remain unavailable. The host subset is explicitly incomplete phase scope, regardless of its eventual score. All8 authored native tests and16 protocol cases remain not_run.

## Integration and recovery

No production model, storage schema, API, migration or behavior changed. Root owns shared status and the UI copy correction. The first136 outputs and old57 outputs are preserved. External diagnostic packages and scratch output remain in task-specific caches; only bounded synthetic logs/manifests are retained in the repository. No health data, credentials, production actions or diagnostic launch switches were introduced.

## Next task

Root independently reviews this frozen harness and controls. Contract qualifies its adapter against the updated counts and real foreign-error control, then runs all136 mutation points again. Independently audit that actual report without rewriting the first campaign. Continue only eligible P0 work; strict phase order still prevents P1–P8 advancement.
