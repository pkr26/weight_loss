# Task Handoff: P0-06 synthetic study flows

## Identity and result

- Task/work package: P0-06-study-flows / P0-06.
- Owner: `/root/security_review`; independent reviewer: LEAD `/root` or delegated `/root/contract_baseline`, recorded separately.
- Result: implemented synthetic presentation state and UI source, with passing pure-state implementation checks. Independent review pending; full native acceptance and P0 remain blocked.
- Baseline: original router SHA-256 `e431f3dacf736ae360690cdfb7bcf567da70be3b137a2f5fd0816415921375ca` retained unchanged; no Git commit or successful iOS build.
- Traceability: preparatory source/model coverage for P0-NAV-03/04/05/06, Q-UX-01/02, Q-PLAN-03, Q-ONB-05, Q-COACH-01/03 and Q-DATA-09. No complete native QA case or production requirement is verified.

## Changes

Added Foundation-only, Sendable [StudyFlowState](../../Prototypes/Navigation/Sources/NavigationState/StudyFlowState.swift), a [SwiftUI study view](../../Prototypes/Navigation/Sources/NavigationUI/StudyFlowView.swift), MainActor session integration in [NavigationStudyView](../../Prototypes/Navigation/Sources/NavigationUI/NavigationStudyView.swift), and [flow invariant checks](../../Prototypes/Navigation/Checks/NavigationCheckSuite/StudyFlowChecks.swift) registered in the existing suite. The task brief and this handoff describe the bounded study scope. Exact hashes are in `evidence/P0-06-study-flows/source-hashes.json`.

The disruption example records a declared fixed sample start/end/zone, explicit source, before/after check-in choice and future effective day. Proposing and editing never apply a choice; explicit acceptance applies only when the future sample day arrives. Cancel preserves the reviewed preview, saving an edit issues a new identity-bound preview ID, and obsolete/expired/late acceptance fails. Changed circumstances flag an accepted example for review while retaining its prior choice and immutable history cards. No physiological target, duration or production plan changes.

The return card offers a small optional action, continued break or dismissal, without backfills, punishment or compensatory restriction. One projection supplies all Today/reminder/Coach study summaries. Non-fasting/maintenance and detail changes require explicit review while an illustrative card or dirty draft remains. Cancel preserves the prior choice; confirmation retains the original navigation drafts and routes. Preferences never grant eligibility. Unknown/unavailable eligibility and non-fasting/maintenance suppress sample fasting/weight prompts. The sample End bridge bypasses both pending decisions and retains drafts; sample identity reset clears both presentation models.

Data examples distinguish unsaved draft, local-only, queued, acknowledged, conflict, stale source, missing, explicitly known synthetic zero, unavailable and export receipt. Recovery text explains the corresponding route without performing a retry, save, upload, permission grant, export or restore. A source attempt is not a source success; neither missing nor unavailable proves denied permission. A selected acknowledgment fixture is explicitly synthetic. No account, network, consent, durable history, outbox, clinical formula, permission or domain `shared_context` model is introduced.

## Verification evidence

All evidence paths below are within `evidence/P0-06-study-flows/`.

| Command/review | Environment and fixtures | Actual result | Evidence |
| --- | --- | --- | --- |
| `swift run --package-path Prototypes/Navigation --scratch-path /Users/pradeepreddy/Library/Caches/weight-loss-dev-tools/navigation-study/study-flows NavigationChecks` | Actual Swift6.4/CLT macOS27 arm64, same original router plus new pure state, fixed synthetic days/zone | 34 scenarios, 80,509 assertions, 0 failures; original22 scenarios retained and12 new scenarios | `navigation-checks.txt`, `implementation-checks.json` |
| `swiftc -frontend -parse` of both UI files | Swift parser only | Exit0; syntax parses | `ui-parse.txt` |
| Pinned SwiftFormat0.64.7 `--lint --swiftversion 6` on5 owned source/check files | Verified cached tool | Exit0;0 files require formatting | `format-lint.txt` |
| Current-source `swiftc -typecheck -swift-version 6` against the actual compiled state module | Selected CLT/MacOSX27 SDK | Exit1: missing SwiftUIMacros StateMacro implementation and follow-on state/binding diagnostics; no semantic SwiftUI pass | `ui-typecheck-blocked.txt` |
| Documentation validation | Current repository plan | Result recorded after final handoff write | `plan-validation.txt` |
| Independent engineering review | Frozen source/check hashes | Pending separate reviewer result | Root/delegated reviewer output |

An initial new test compile used a nonexistent router `outcome` name; the assertion was corrected to the existing `notice == .endTaskOnly` API before the passing run. No production router change or suppressed compiler error was used. Preserved linker search-path warnings identify missing CLT framework resources. Passing CLI/parser/format checks do not establish an iOS/SwiftUI build or runtime behavior.

## Remaining risks and blockers

- Full compatible Xcode/SDK/test/runtime resources remain required for semantic native build, actual interaction/focus/keyboard, VoiceOver, largest text, dark/contrast/motion and device findings. All16 protocol scenarios remain `not_run`; source preparation is not participant or native acceptance.
- Current source-backed base destination order and Meds insertion remain unknown; provisional layout choices and hidden-Meds navigation rules are retained.
- P0-NAV-04 explicitly says “Dismiss, change destination, relaunch and revisit.” This task retains the UI dismissal choice across in-memory surfaces only. Process termination drops study state; relaunch retention is unimplemented. Its data category is a synthetic UI study choice/identity, not production history. This branch must be explicitly scoped and implemented/reviewed separately if required; it does not imply P2 record persistence must be completed in P0. `protocol-gap-analysis.json` preserves exact wording and acceptance links.
- No qualified mutation run or kill rate covers these new Swift sources. Old copied-package probes and Python component scores cannot cover them. `mutation-scope.json` records the fresh required scope and strict-above95% gate; P0 cannot advance on this result.
- `illustrativeHistoryCards` are immutable labels and all choices are process-memory fixtures. No actual fasting stop, plan, durable save, sync acknowledgment, backup guarantee, clinical eligibility, automated adaptation, reminder or AI advice is implemented. No product security control or qualified clinical/privacy approval is established.

## Integration and recovery

Original `NavigationState.swift` and `Package.swift` remain unchanged. Build scratch output stays outside the repository. New state/check files are automatically included by the existing Swift package targets. The new UI file is covered by the prototype YAML source directory; root owns regenerating/checking the Xcode project to include it. No store/API/schema/rule/dependency migration, pending domain operation or production action exists. Removing the new model/UI/check files and their integration edits removes this study preparation without touching records or services.

Root's external mutation-tool activation uses the older frozen copied22-scenario package; these new sources do not alter that copy. After any review correction, refresh this task's hashes and rerun relevant implementation checks before scoring/reviewing the changed source.

## Next task

Independent review of this frozen source/model evidence, then separately address the precise study-choice relaunch branch, qualify a fresh complete Swift mutation campaign and execute the existing native protocol when the toolchain/source/reviewer/participant requirements are available. Keep P0-05/P0-06 blocked and P1–P8 gated under D033; do not substitute this preparatory study for production features.
