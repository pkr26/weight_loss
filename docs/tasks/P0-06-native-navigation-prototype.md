# Task Brief: P0-06 native navigation prototype source

## Identity

- Task/work package: P0-06-native-navigation-prototype / P0-06.
- Owner: `/root/contract_baseline`, IOS prototype engineering; independent reviewer assigned by root.
- Baseline: current `evidence/P0-execution/baseline.json`; no Git repository/native app.
- Traceability: P0-NAV-01/02/07–11/15/16; Q-UX-01/02, Q-MED-01/06, Q-A11Y-01–05. No end-to-end requirement is verified by source alone.

## Outcome and owned scope

Create real SwiftUI prototype source plus pure, typed interaction state and invariant tests under `Prototypes/Navigation/`. Own this brief, matching handoff and `evidence/P0-06-native-navigation-prototype/` only. Root owns all shared specs/status and production paths. Read D028, product §3, architecture routing/isolation boundaries, the P0-06 native protocol/scenarios and quality UX/accessibility gates.

The prototype requires an explicit, visibly provisional review layout because current source-backed base order and conditional Meds insertion are unknown. Its route model supports independent stacks, Today/global Add food entry, Explore discovery, Me history/awards/challenges, Settings-only local Meds enablement, draft/focus return, safe optional-tab removal and allowlisted navigation-only links. Draft text and sample End are synthetic interaction state; no health record, timer, persistence, recommendation, account or service is implemented.

## Contracts and verification

| Behavior | Evidence required |
| --- | --- |
| Typed stacks and explicit provisional layout | Pure Swift invariant/failure tests; invalid layouts rejected |
| Shared editor/draft return and save/discard/cancel removal | State tests preserve draft identity/text/origin and valid focus; “save” explicitly means prototype session only |
| Links and identity changes | Closed prototype-only route allowlist; hidden Meds links never enable or reveal it; query/mutation-like/stale/private IDs rejected; sample identity reset clears private state |
| Native UI source | Swift6 main-actor UI state; synthetic banner; accessible controls and explicit unavailable boundaries |
| Native build/UI/device/UX | Actual iOS SDK/build/XCUITest/simulator/device/participant evidence required; absent tools remain blocked |
| Mutation | Pure Swift navigation source needs actual Swift mutation results strictly above95%; Python tooling score is not substitute |

Use an isolated local Swift package without third-party dependencies. Test deterministic in-memory navigation using CLI Swift6.4. Generate a prototype-only Xcode project using the already checksum-verified cached XcodeGen if possible; do not create root `project.yml` or production packages. Parse/macOS-build results are labeled separately from iOS execution.

## Privacy, exclusions and handoff

All UI text/drafts are synthetic. No network, account, entitlement, HealthKit, camera, real medication, cloud consent, production URL scheme or user tracking is added. Prototype-only URL text is an unregistered navigation study input, not the final app link contract. No source-order fact, clinical approval, app feature or durable save is inferred. No migration occurs. Record actual commands/hashes, source and runnable checks; keep iOS/Swift mutation/user/accessibility blockers open for root's phase assessment.
