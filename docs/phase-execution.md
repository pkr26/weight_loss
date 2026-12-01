# Execution through P10

The November 29 implementation request covers all phases through P10. Continue
testing after every phase and require a mutation kill rate **strictly greater
than 95%** before advancing. Use this sequence with the canonical
[implementation plan](implementation-plan.md) and [backlog](backlog.json).

Implement work in phase order. Under the user's November 30 clarification
(D045), finish the earliest unfinished phase's required evidence and mutation
gate before starting new implementation in the next phase. Pending evidence
does not authorize skipping ahead. Keep explicit user-approved deferrals,
including the D037 physical VoiceOver walkthrough, visible at their later gate.
Previously completed later-phase components remain preserved, with their
limited acceptance and open integration work recorded. P8 verifies the shared
context contract. P9 owns the signed Watch check.

| Phase | Implementation and verification before advancement |
| --- | --- |
| P0 | Executable contract fixtures, security/data-flow review, policy/content preparation, pinned native/backend toolchain and reviewed native interaction evidence. Unit/contract tests and mutation tests cover executable P0 validation/tooling. |
| P1 | Generated native targets, Foundation-only Swift 6 domains, design/accessibility baseline, local backend and CI entrypoints. Clean build, import/concurrency rules, local SQL/gateway tests and mutations. |
| P2 | Protected transactional records/outbox, migrations, account/consent, revisioned sync, export/reset/deletion. Failure injection, two-user authorization, stale generation, lifecycle races and mutations. |
| P3 | Reviewed eligibility, timestamp fasting, presets/plans, correction, reminders, local device and cross-device behavior. DST, termination, overlaps, save failure, early stopping and mutations. |
| P4 | Habits/measurements, HealthKit, authorized partners and medication records. Unit/provenance/deduplication/permission/privacy tests, actual device/integration evidence, required qualified policies and mutations. |
| P5 | Manual/text/photo/barcode review, saved meals, nutrition totals, consent-bound AI gateway and reviewed targets. Adversarial/portion/cancellation/late-result/cost evaluations and mutations. |
| P6 | Full retained history and charts, corrections, source/coverage and reviewed insights. Fixture/export reconciliation, missing versus zero, accessibility/performance and mutations. |
| P7 | Versioned awards, separate streak/consistency, challenge windows and private social invitations. Retry/deduplication/retroactive edit, membership/privacy/accessibility and mutations. |
| P8 | Purpose-scoped shared context, reviewed adaptation/coach, original reviewed library, metabolic/medication estimate boundaries. Context expiration, injection, stale proposals, clinical/editorial/content/media evaluations and mutations. |
| P9 | Widgets, Watch, complications, App Intents and supported quick actions. Verify signed hardware, minimum-OS availability, pending/reconnect states, privacy, safe End and applicable mutation tests. Evaluate the optional Live Activity under its acceptance criteria. |
| P10 | Full requirement and release evidence, independent security and quality review, approved claims and disclosures, recovery drills, and release readiness. Run the applicable release, regression and mutation checks. |

## Component advancement

The implementer completes one bounded task and records implementation checks.
A separate code reviewer and a separate tester assess the same component
revision. Both report their outcome and evidence. Fix findings and repeat
affected checks before starting the next implementation task. Component approval
and the whole-phase mutation, device and qualified-review gates are separate.

## Qualifying the whole phase

The gate supports Python AST component reports and the mixed-v1 phase report.
P0-05 owns qualification of the complete Python and Swift scope. The reviewed
phase plan pins component inventories. P0's phase status points to the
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

For each phase, claim a ready package, implement within its contracts, run its
applicable tests, investigate surviving mutants, improve behavior tests, rerun and
retain the complete report. Score = killed / (killed + survived), with zero mutants
rejected. Invalid mutants, timeouts and infrastructure failures never count as
killed; an incomplete run fails the gate. Exclusions require an explicit reviewed
reason and may not hide untested production paths. Report the exact operator set,
source files/hashes, test command and mutant counts; a passing score on tooling
cannot establish application, clinical or device readiness.

All mandatory packages and their actual evidence/reviews must pass as well as the
test and mutation gates. No phase skips, fabricated tests, stub integration claims,
reduced threshold or silent clinical/provider substitution are authorized. Keep
unavailable acceptance criteria visible and finish independent work in the current
phase. P9 and P10 now fall within implementation and readiness scope.
Deployment and publication follow the repository's authorization process.
