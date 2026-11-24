# Task Handoff — P0-06 native prototype readiness

## Identity and result

- Task/work package: P0-06-prototype-readiness / P0-06.
- Owner: `/root/policy_preparation`, DESIGN/QA preparation. Independent protocol review owner: LEAD `/root` with DESIGN/QA.
- Result: **blocked for unexecuted native acceptance**; execution-ready preparation delivered. Root records canonical state in backlog/status.
- Baseline: `evidence/P0-execution/baseline.json`; no native build or Git baseline exists.
- Requirement IDs verified: none. Traceability includes Q-UX-01/02, Q-A11Y-01–05 and the navigation/End/voluntary-non-fasting/status/Meds obligations.

## Changes

Added the [task brief](../tasks/P0-06-prototype-readiness.md) and [native prototype protocol](../reviews/P0-06-prototype-protocol.md). The protocol defines source-order freeze, native entry conditions, exact display/accessibility/lifecycle matrix, sixteen scenario paths, six-participant moderated study, stop/retest rules, a separate later four-week formative study and concrete required evidence. It preserves unknown current tab ordering/Meds insertion and separates original interaction contracts from competitor observations.

Added `evidence/P0-06-prototype-readiness/scenarios.json`, with steps, expected results, fixtures, canonical QA IDs, evidence and blockers for all sixteen scenarios. Every execution remains `not_run`; no actual result/reviewer is invented. Added fresh local tool probes, a blocker assessment and structural coverage evidence under the same directory. No existing product/HTML/shared-state file or runtime source was edited.

## Verification evidence

| Check | Actual result | Evidence |
| --- | --- | --- |
| `xcode-select -p`; `xcodebuild -version`; `xcrun --find simctl`; `xcrun --sdk iphoneos --show-sdk-path` | Selected CommandLineTools; native Xcode/simctl/iPhone SDK probes fail; no native source/config paths found at probe | `evidence/P0-06-prototype-readiness/environment-probe.json` |
| Inline protocol/registry cross-check | 16 unique complete scenario records; all QA references exist; all native results remain not_run; all five accessibility families and key route/End/status/Meds/non-fasting paths covered | `evidence/P0-06-prototype-readiness/coverage-check.json` |
| `python3 scripts/validate_plan.py` | Passed current structure/link validation; 0 implementation requirements verified | `evidence/P0-06-prototype-readiness/plan-validation.txt` |

No native prototype, simulator/device test, participant task, VoiceOver walkthrough, adequate current-source order/route capture or mutation test ran. A metadata coverage check cannot establish native acceptance or a mutation kill rate. Root's P0 executable-tool mutation report remains separate and cannot close these missing tests.

## Remaining risks and exact unblock checklist

1. IOS/BACKEND resolve P0-05/O014: full compatible Xcode/SDKs, version/dependency locks and actual runtime/clean-build proof. No full-Xcode path or working native toolchain was supplied.
2. LEAD/QA resolve O013/O010: sufficiently dated/versioned current screenshots/source evidence or an authorized iPhone walkthrough for remaining mode-off/on order, Meds insertion, Add and nested-route gaps. Record app/date and known OS/build metadata without inventing it; authenticated access is unnecessary where public evidence suffices. Existing supplied records explicitly leave order unknown.
3. IOS/DESIGN implement the native SwiftUI synthetic prototype and test targets, without embedding HTML or loading unapproved clinical rules. Execute all scenarios/configurations and run applicable native/domain/mutation tests against the exact source.
4. DESIGN/QA approve the minimized protocol/access/retention/withdrawal plan and arrange six consenting target participants including accessibility input through an authorized route. Run critical tasks; at least 5/6 unassisted per task and zero unable to find End; record every failure/intervention/withdrawal and retest dangerous misunderstandings.
5. IOS/QA provide actual simulator/device/signing coverage needed for any claimed phone/hardware/minimum-OS behavior under O008/O011. Ownership/account availability is not inferred from absent evidence. Later P3-07/P9/P10 real-device gates remain separate.
6. Independent DESIGN/QA review actual findings/artifacts and root verify every mandatory P0 package plus tests and mutation kill rate strictly above 95% before advancing.

The [blocker assessment](../../evidence/P0-06-prototype-readiness/blocker-assessment.json) assigns exact criteria, roles and independent work. P0-06 cannot be marked implemented/verified for native behavior from this protocol. The four-week study is later formative work after relevant local-device acceptance; its preparation is provided without falsely requiring completed multiweek results to close initial P0.

## Data, migration and recovery

Only synthetic scenario metadata is added. Future study notes/recordings need purpose/consent and bounded access/retention review. No participant is asked to fast, use medicine or disclose personal health records. There is no schema/API/runtime migration, deployment or production change. Preserve current protocol/evidence versions when later execution adds dated actual outcomes; do not retroactively replace not-run evidence with invented passes. Root owns all canonical shared files.

## Next task

Resolve the full-native-toolchain and current-order evidence, then implement/execute the bounded P0-06 prototype under its actual contracts. Continue remaining ready P0 work; do not bypass the user-required phase gate to start or declare P1–P8 complete.
