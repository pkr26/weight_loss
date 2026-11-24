# Task Brief: P0-06 synthetic study flows

## Identity

- Task/work package: P0-06-study-flows / P0-06.
- Owner: `/root/security_review`, prototype engineering.
- Independent reviewer: LEAD `/root` or delegated `/root/contract_baseline`; no self-verification of native acceptance.
- Baseline: existing synthetic navigation model SHA-256 `e431f3dacf736ae360690cdfb7bcf567da70be3b137a2f5fd0816415921375ca`; no Git repository/commit or successful iOS build.
- Preparatory scenario IDs: P0-NAV-03/04/05/06, Q-UX-01/02, Q-ONB-05, Q-COACH-01/03, Q-DATA-09. No product requirement is completed by a study fixture.

## Outcome and read first

Complete the missing interaction-study previews for disrupted routines, a constructive return or continued break, elective non-fasting/maintenance and understandable data status. Read current README/status/decisions/phase plan/P0-06 backlog/workflow, product/design, architecture/data/privacy/quality contracts, the P0-06 protocol and the existing prototype handoff. D028/D032/D033 remain governing; no production planner/context/clinical contract is introduced.

## Owned scope

- New `Prototypes/Navigation/Sources/NavigationState/StudyFlowState.swift`.
- `Prototypes/Navigation/Sources/NavigationUI/NavigationStudyView.swift` and optional new `StudyFlowView.swift` there.
- Existing `Checks/NavigationCheckSuite/NavigationCheckSuite.swift` plus a helper check file inside that target.
- This task brief, `docs/handoffs/P0-06-study-flows.md`, `evidence/P0-06-study-flows/`.
- Original `NavigationState.swift`, `Package.swift`, shared contracts/status/backlog and the old copied mutation qualification package remain under other owners and unchanged.

Pure values are Foundation-only and Sendable. The observable SwiftUI session is explicitly MainActor. Synthetic preview IDs bind the study identity/revision; fixed example days/labels are study fixtures, not calendar/target algorithms. No timer, record/history database, outbox/sync/AI/consent/network, medication advice or production `shared_context` is implemented.

## Acceptance and verification

| Scenario | Observable study behavior | Meaningful verification |
| --- | --- | --- |
| P0-NAV-03 | Inspect before/after sample routine and future effective day; edit/cancel, accept/decline, changed circumstances, expiry and late stale actions | CLI tests validate future-only review, IDs/revisions, unchanged accepted/history examples, stale rejection and consistent surface projections. |
| P0-NAV-04 | Choose one optional small step, continued break or dismissal; no compensatory restriction or recurring prompt in another study surface | CLI return/break/dismissal propagation and voluntary resumption cases. |
| P0-NAV-05 | Change elective experience/detail after explicit sample/draft review; cancel preserves choices and drafts; returning to fasting does not grant eligibility | CLI bridge tests retain original router drafts/stacks/End and fixed history; unknown eligibility never gains a prompt. |
| P0-NAV-06 | Inspect distinct missing/known-zero/draft/local/pending/acknowledged/conflict/stale/unavailable/export examples | CLI tests reconcile truth flags and recovery explanations without fake acknowledgment, permission denial or restoration guarantee. |
| Recovery/privacy | Sample End remains reachable and no flow choice enables Meds/consent, mutates a health record or carries private study state into another identity | Existing navigation checks plus identity/End/flow bridge failure cases and independent source review. |

Run the actual dependency-free Swift CLI suite against the same model, parse changed SwiftUI sources, run pinned formatting checks where available and validate documentation. Required native rendering, VoiceOver/large text, user study and complete Swift mutation acceptance remain blocked; preserve that distinction. No Python mutation score is applied to Swift source.

## Data, blockers and integration

Only bounded synthetic presentation choices in memory; no user health data, permissions, real account/recipient, durable save, clinical formula, schema migration or production action. Real native/test framework resources, actual participant/accessibility findings, adequate current tab-order evidence and qualified complete mutation testing remain separate open criteria. Root's mutation activation probes use the older copied/frozen package and do not authorize scoring this new source.

Provider order: add pure fixture state/bridge, extend runtime checks, integrate SwiftUI study cards, record exact source hashes/commands and obtain independent engineering review. Keep the provisional layout chooser, hidden-Meds link rules and accessible sample End. Package/phase stays blocked until actual complete acceptance passes; next work remains P0.
