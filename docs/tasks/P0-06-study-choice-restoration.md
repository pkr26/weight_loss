# Task Brief: P0-06 study-choice restoration

## Identity and outcome

- Task/work package: P0-06-study-choice-restoration / P0-06.
- Owner: `/root/security_review`; independent reviewer: LEAD `/root` or delegated `/root/contract_baseline`.
- Baseline: preceding study-flow source/check hashes in `evidence/P0-06-study-flows/source-hashes.json`;34 CLI scenarios/80,509 assertions. Original router remains `e431f3dacf736ae360690cdfb7bcf567da70be3b137a2f5fd0816415921375ca`.
- Required branch: P0-NAV-04 “Dismiss, change destination, relaunch and revisit.” This is a synthetic UI dismissal receipt, not P2 health-record/history persistence or completed native process testing.
- Read current README/status/decisions/phase plan/P0-06/workflow and architecture/data/security/design/quality/protocol. D032/D033 phase and synthetic boundaries remain in force.

## Owned scope and small contract proposal

Own `Sources/StudyPersistence/`, a new immutable receipt DTO in `Sources/NavigationState/`, `Package.swift`, check-suite/helper/CLI/XCTest wrapper, UI session integration, this task/handoff and `evidence/P0-06-study-choice-restoration/`. Original `NavigationState.swift`, shared specs/status, prototype project/YAML, old frozen mutation copies and production code remain outside scope. Root coordinates the new `StudyPersistence` library product in the generated UI project.

The sole persisted JSON object is version1 with exactly `schemaVersion: 1`, `generation: <opaque UUID>`, and `returnCardDismissed: <Boolean>`. DTO values are immutable Codable/Equatable/Sendable; decoding rejects unsupported version, invalid types and extra/missing keys. No user ID, timestamp, draft, history, experience, eligibility, plan, link, health text or consent enters this file. No existing production schema/API changes.

Proposed boundaries, sent to LEAD before source edits:

1. Foundation-only `StudyReceiptStore` actor implements an async Sendable storage port over an injected URL and synchronous Sendable file-access port. No await occurs inside a read/compare/atomic-write transaction. Reads return explicit missing/valid/corrupt/future/unavailable states and an opaque bounded read revision; unknown is never a confirmed false.
2. Writes compare the current file to the captured revision. A reset may also replace the same prior opaque generation to absorb an earlier queued dismissal; it cannot replace another new generation. This prevents old queued saves/resets overwriting a new study generation. File-backed writes are atomic, excluded from backup and use complete file protection on iOS; actual iOS protection remains unverified here. Only one actor owns a URL within a process; multi-process shared storage is not offered.
3. A pure Sendable presentation reducer in the persistence module issues identity-bound operation tokens. Late load/save/reset completions and cancelled waits cannot mutate a new identity or overwrite a newer UI choice. It distinguishes pending, confirmed, unavailable/corrupt/future, stale and cancellation-unknown states. Reset reads a current revision before writing a fresh false receipt; no durable reset/dismissal success is published before successful storage. An IO error after a write may mean unknown outcome, requiring reload.
4. MainActor UI launches async IO while End, navigation and manual drafts remain usable. It restores only a confirmed dismissal, labels other choices ephemeral, offers explicit reload/cancel/retry/reset, and never persists draft/history/model state. In-memory identity reset is immediate but durable receipt reset stays visibly pending/unconfirmed until storage succeeds.

## Acceptance and meaningful tests

- Preserve34 existing scenarios. Add real temporary-file write/reload through a fresh actor, exact persisted-key/value inspection, missing versus confirmed false, corrupt/future/oversized/unavailable, protection/backup observations available on macOS, failed writes, reset and stale queued command cases.
- Exercise pure presentation completion tokens for late load, newer manual choice, cancelled wait, late save, reset while save/load pending and different study identities. Never count a runtime crash as a mutant kill.
- Repair the existing provisional-layout check's unguarded index while retaining exact count/position assertions: a disabled-Meds mutant must produce assertion failure rather than process trap. Coordinate the known old57-mutant runtime result with author; do not edit that frozen result.
- Run actual async dependency-free CLI checks with Swift6 isolation, parse current UI, pinned formatting and documentation validation. Fresh complete current-source Swift mutation is required after freeze; old57 runs cannot cover these changes.

## Limits, recovery and dependencies

All receipts are synthetic UI-only state in the prototype's private application-support directory, not a protected production health database. Unknown/corrupt/future data requires explicit recovery; no automatic destructive migration. Tests use injected temp paths and synthetic data. Full iOS semantic/native/process/VoiceOver/user findings remain not_run. Full P0 and P1–P8 phase advancement remain blocked pending actual acceptance and strict-above95% complete mutation evidence. No purchases, contact, production deployment or external services are involved.
