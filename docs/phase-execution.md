# Execution through P10

The November 29 implementation request covers all phases through P10. Continue
testing after every phase and require a mutation kill rate **strictly greater
than 95%** for phase acceptance. Use this sequence with the canonical
[implementation plan](implementation-plan.md) and [backlog](backlog.json).

Under D045, complete phase acceptance and mutation gates in order. The user's
December 3 direction (D048) permits local implementation through P10 in phase
order as each component's implementation dependencies become ready. Record
the active component and keep pending evidence in its owning phase.
Simulator, integration, security, participant and qualified reviews retain
their original acceptance gates. Defer all actual
physical-device checks, including the D037 VoiceOver walkthrough and signed Watch
tests, to the [P10-03 verification ledger](deferred-device-verification.md).
Retain existing later-phase components and their documented integration work.

| Phase | Implementation and evidence required for acceptance |
| --- | --- |
| P0 | Executable contract fixtures, security/data-flow review, policy/content preparation, pinned native/backend toolchain and reviewed native interaction evidence. Unit/contract tests and mutation tests cover executable P0 validation/tooling. |
| P1 | Generated native targets, Foundation-only Swift 6 domains, design/accessibility baseline, local backend and CI entrypoints. Clean build, import/concurrency rules, local SQL/gateway tests and mutations. |
| P2 | Protected transactional records/outbox, migrations, account/consent, revisioned sync, export/reset/deletion. Failure injection, two-user authorization, stale generation, lifecycle races and mutations. |
| P3 | Reviewed eligibility, timestamp fasting, presets/plans, correction, reminders, simulator lifecycle and cross-device integration. DST, termination, overlaps, save failure, early stopping and mutations. |
| P4 | Habits/measurements, HealthKit, authorized partners and medication records. Unit/provenance/deduplication/permission/privacy tests, integration evidence, required qualified policies and mutations. |
| P5 | Manual/text/photo/barcode review, saved meals, nutrition totals, consent-bound AI gateway and reviewed targets. Adversarial/portion/cancellation/late-result/cost evaluations and mutations. |
| P6 | Full retained history and charts, corrections, source/coverage and reviewed insights. Fixture/export reconciliation, missing versus zero, accessibility/performance and mutations. |
| P7 | Versioned awards, separate streak/consistency, challenge windows and private social invitations. Retry/deduplication/retroactive edit, membership/privacy/accessibility and mutations. |
| P8 | Purpose-scoped shared context, reviewed adaptation/coach, original reviewed library, metabolic/medication estimate boundaries. Context expiration, injection, stale proposals, clinical/editorial/content/media evaluations and mutations. |
| P9 | Widgets, Watch, complications, App Intents and supported quick actions. Verify availability guards, pending/reconnect states, privacy, safe End and applicable mutation tests. Register signed hardware checks for P10-03. Evaluate the optional Live Activity under its acceptance criteria. |
| P10 | Full requirement and release evidence, independent security and quality review, approved claims and disclosures, recovery drills, and release readiness. Run all deferred physical-device checks and the applicable release, regression and mutation checks. |

## Component advancement

The implementer completes one bounded task and records implementation checks.
A separate code reviewer and a separate tester assess the same component
revision. Both record the revision and evidence. After any correction, obtain
green verdicts from both on the same final revision before implementing the next
component. Component approval, whole-phase verification and final physical-device
verification each require their own evidence.

## Qualifying the whole phase

P0-05 requires verified local and CI toolchain availability, exact pins,
compatibility, and the applicable license/SBOM triage and transitive
review. D022 and architecture section 2 govern environment evidence.
The manual hosted Apple workflow is an available verification method.
Equivalent verifiable evidence for the selected exact CI environment
can meet the same requirement. Missing push authentication leaves local
P0 implementation available.

SEC-033 governs dependency locks, owners, update paths and review.
Record each unresolved license issue against the actual dependency,
use and applicable obligation. OCI publisher-signature discovery and
recursive Nix build/patch/source reconstruction retain their bounded
investigation scope. Additional proof methods become phase requirements
only when an applicable specification or dependency obligation requires
them. P1-06 owns production build/CI checks. P10 verifies signed release
reproduction and final security review, including closure of the known
exploitable critical/high findings required before release.
[Toolchain contract](architecture.md) · [Supply-chain control](security-and-privacy.md#sec-033--review-and-pin-the-supply-chain)

P0-06 retains the actual moderated findings required by Q-UX-01 and
Q-UX-02, including at least six target participants, accessibility input, five
of six completing each critical task unassisted and every participant
finding End. The protocol records actual consent and reviewed findings for P0
acceptance. D048 permits local development through P10 while that study is pending.
D045 defers physical-device execution to P10-03.
[Quality requirements](quality-and-testing.md) · [Study protocol](reviews/P0-06-prototype-protocol.md)

The gate supports Python AST component reports and the mixed-v1 phase report.
P0-05 owns qualification of the complete Python, Swift and browser map scope.
The reviewed phase plan pins component inventories. P0's phase status points to the
[approval record](../config/mutation-approval.P0.json), which holds the independent
plan and result digests. Keep the final approval record outside the mutation
inputs so approval can preserve the status fingerprint. P1-06 extends qualification to the relevant
Swift, Deno and database checks. Agree on the phase source inventory and
per-runtime operators, commands and baseline checks before the run.

Bind each report to its phase, build/source, fixtures, tool versions and
configuration. Check the complete expected mutant inventory, reject missing,
duplicate, stale and ambiguous results, and require known-fault controls for new
adapters. A compile failure or infrastructure failure supplies no behavioral
kill. Report each component's counts and compute the phase rate from the
deduplicated complete kill and survivor counts. Require the existing
strictly-greater-than-95% phase rate. Changed inputs require fresh evidence for
affected scope. Archive previous reports with their original inputs.

For each phase, claim a ready package or an actionable component within a blocked package, implement within its contracts, run its
applicable tests, investigate surviving mutants, improve behavior tests, rerun and
retain the complete report. Score = killed / (killed + survived), with zero mutants
rejected. Invalid mutants, timeouts and infrastructure failures never count as
killed; an incomplete run fails the gate. Exclusions require an explicit reviewed
reason and may not hide untested production paths. Report the exact operator set,
source files/hashes, test command and mutant counts; a passing score on tooling
cannot establish application, clinical or device readiness.

All mandatory packages must pass the acceptance due in their phase, including
all nonphysical tests, reviews and the full mutation gate. Keep unavailable
acceptance criteria visible. Local implementation may continue in phase order
with components whose actual implementation prerequisites are ready. Pending
acceptance, release and qualified-review decisions follow their existing gates.
Deployment and publication follow the repository's authorization process.
