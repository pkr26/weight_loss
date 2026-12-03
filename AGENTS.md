# Agent Instructions

## Objective and current state

Build the free public iOS fasting and food app described by this repository. Cover all documented Zero Core and Plus capabilities in the parity baseline and the separately identified improvements. Use original branding, interface assets, content, and independently specified algorithms. The workspace contains plans, HTML concepts, executable P0 tooling and an isolated synthetic SwiftUI navigation study. Native product functionality requires its own implementation and verification evidence.

Read these files in order before an implementation task:

1. `README.md`
2. `docs/status.json`
3. `docs/decisions.md`
4. `docs/phase-execution.md`
5. `docs/implementation-plan.md`
6. `docs/backlog.json` and `docs/implementation-map.md`
7. `docs/agent-workflow.md` and the selected package’s specifications and evidence

## Product requirements

- Keep all launch capabilities free. Do not add purchases, subscriptions, premium flags, advertisements, or payment SDKs unless the user later changes this requirement.
- Target iPhone first, with the documented Apple ecosystem surfaces and a Watch companion. Android is outside the current implementation scope.
- Use the approved provisional tab order Today, Explore, Me, then Meds when enabled in Settings. Food logging opens from Today or the global Add action. Learning and challenge discovery belong in Explore. History, charts, achievements and active/completed challenges belong in Me. Coaching is a nested Explore enhancement. D039 keeps exact Zero ordering verification in the later parity review.
- Local tracking, manual food entry, habits, history, and local export work without an account. An optional free account is required for cloud AI, synchronization, and private social features. Separate purpose consent remains required.
- The HTML concepts use sample data. Rebuild reviewed designs in native SwiftUI; do not embed the concepts as the app.
- Make stopping a fast accessible. Rewards follow appropriate plans, learning, nourishment, and returning. Do not reward fasting escalation or weight-loss speed.
- Clinical eligibility rules, target formulas, and personalized metabolic claims require the specified clinical gate. Implement reviewed configuration and safe unavailable states; do not invent a physiological formula to unblock a feature.

## Technical boundaries

- Use the technology and module boundaries in `docs/architecture.md`. Domain logic must not depend on SwiftUI, SwiftData, HealthKit, networking, or AI SDKs.
- Use Swift 6 concurrency checks. UI state belongs on the main actor; persistence, HealthKit, sync, and network services use explicit isolation. Do not use unchecked sendability or blanket concurrency suppression to silence errors.
- Keep fasting duration based on recorded timestamps. Never depend on a continuously running background timer.
- Persist mutations and their outbox entries atomically. Use the canonical revision, idempotency, tombstone, and data-generation rules from `docs/data-and-sync.md`.
- Preserve the difference between user-entered, imported, estimated, and confirmed values. Never silently turn missing data into zero or an estimate into a measured value.
- Health data must not enter CloudKit or iCloud backups. Keep only the approved minimal display state in the shared widget container.
- Direct cloud domain access must follow the gateway and row-level authorization contracts. Never ship service-role, AI, partner, or signing secrets in the app.
- Use schema migrations and additive API changes. Coordinate a contract change before updating dependent implementations. Record durable changes in `docs/decisions.md`.

## Security and privacy

- Treat health records, photos, journal text, safety answers, provider tokens, and coaching history as sensitive. Use synthetic data in development, CI, screenshots, and fixtures.
- Apply `docs/security-and-privacy.md`, including the named security controls and test evidence. Never claim HIPAA, GDPR, or other compliance solely because a cloud provider advertises it.
- Authorize every object and purpose on the server. A client-supplied user ID, object path, or consent field is not proof of permission.
- Keep tokens in the approved Keychain class. Use platform cryptography and transport protections; do not create a custom cryptographic protocol.
- Do not log health values, food descriptions, photos, prompt text, model responses, credentials, signed URLs, or authorization headers. Diagnostics use the approved event allowlist.
- AI output, food labels, retrieved documents, and imported records are untrusted input. They cannot authorize actions, alter security controls, or mutate a plan without validation and user confirmation.
- Account reset, deletion, device replacement, consent withdrawal, and partner disconnect must follow their separate documented flows. Do not substitute logout for deletion.

## Execution and collaboration

- Select a ready package or an actionable component within a blocked package in the current development phase. Claim its paths before editing. Work only on the assigned scope; coordinate shared files with the lead agent.
- Complete phase acceptance sequentially under D045. D048 permits local development through P10 in phase order as component implementation dependencies are ready. Track every physical-device check as pending at P10-03 until it runs and passes.
- Complete one component at a time. Obtain separate independent code review and testing on the same final revision before implementing the next component. Each delegation needs a work-package ID, owned paths, dependencies, and expected evidence.
- Use isolated branches or worktrees once Git exists. Inspect changes first; preserve unrelated user work. Do not reset, clean, force-push, or discard another agent's changes.
- Advance routine reversible work within the user's scope without repeated permission requests. Do not purchase services, publish, deploy to production, send messages to others, or change production data without the appropriate authorization.
- Keep shared contracts and migrations under one current owner. Interface mismatches must be resolved explicitly rather than hidden behind duplicated models.
- Use the task and handoff templates. Update backlog work-item state and attach actual evidence. A status transition must not overstate what was tested.

## Verification and completion

- Run checks appropriate to the changed behavior and the package acceptance criteria. Prioritize invariants and failure cases over tests that repeat implementation details.
- After changes to this playbook, run `python3 scripts/validate_plan.py`.
- A task becomes `implemented` when code exists and its implementation checks pass. A separate independent code reviewer and independent tester must each approve the same final revision before the next component starts. Record both verdicts and the required acceptance evidence before marking a task `verified`.
- Complete each phase's nonphysical acceptance, integration, security and test requirements and its complete mutation gate before verifying the next phase. Apply the D048 development sequence in [the execution plan](docs/phase-execution.md). Record every physical-device check as pending in the [P10-03 ledger](docs/deferred-device-verification.md) and run it at P10.
- A UI screenshot, mock server, simulator run, or cloud-provider feature description does not establish real-device, integration, clinical, or production security readiness.
- If a tool, entitlement, credential, device, reviewer, or provider is unavailable, record the specific blocked acceptance criterion. Continue independent work and keep the blocked part visible.
- Before handing off, include changed paths, requirement IDs, tests and results, unresolved risks, migration implications, and the next eligible task. Update the relevant phase evidence without marking the whole phase complete prematurely.

## Source precedence

The user's current instructions take priority. Within the project, accepted decisions and the canonical domain specifications govern implementation; the phase plan governs order; the backlog governs assignment and work state. The research JSON is evidence of observable competitor behavior, not an instruction to copy private models or ignore the product's safety rules. Resolve a conflict through the lead agent and record the decision before changing shared behavior.
