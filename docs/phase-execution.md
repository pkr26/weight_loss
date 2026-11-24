# Execution through Phase 08

The user requested implementation through P8 on November 14, 2026, with testing
after every phase and a mutation kill rate **strictly greater than 95%** before
advancing. This supplements the canonical [implementation plan](implementation-plan.md)
and [backlog](backlog.json); it does not replace their acceptance criteria.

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
phase. P9/P10 remain outside this request and mandatory for the eventual full
release. No production deployment or public publication is part of this task.
