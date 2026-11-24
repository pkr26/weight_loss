# Task Brief: P0-02 contract baseline

## Identity

- Task ID: P0-02-contract-baseline
- Work package: P0-02
- Requirement IDs: none directly verified; preparatory boundary for P1/P2 and all later command consumers.
- Owner: contract_baseline / IOS and BACKEND engineering.
- Independent reviewer: root assigns a separate engineering reviewer after implementation.
- Baseline: `evidence/P0-execution/baseline.json`; no Git repository exists.

## Outcome

Specify a versioned, executable subset of the canonical v1 command/service contract. The same synthetic fixtures will be consumed by future Swift, TypeScript and database tests. Validation proves the documented envelope and selected payloads; it does not authorize a request or establish native/backend integration.

## Read first

README, project status, D005–D015/D020/D028–D031, phase plan, P0-02 backlog, agent workflow, and the architecture, data/sync, security/privacy, product/design and quality specifications. Data/sync §§2–3/6–9 own wire identity, time, preconditions, replies, errors and consent. Contract version: `0.1.0`, proposed until independent review.

## Owned scope

- `Contracts/`, `scripts/validate_contracts.py`, `scripts/tests/test_validate_contracts.py`.
- This brief, matching handoff, and `evidence/P0-02-contract-baseline/`.
- Root owns canonical specs, decisions, backlog/status and phase/mutation tooling; changes require coordination.
- Inputs: synthetic JSON documents. Outputs: validated fixtures or a safe field-path/reason diagnostic, never document values.
- Success, invalid, conflict, retry, generation and consent shapes remain distinct. Exact retries retain command IDs. A schema match is never permission or server acceptance.
- Exclusions: service implementation, native types, persistence, auth/session verification, clinical rules and freezing the entire aggregate payload catalog.

## Acceptance and verification

| Contract | Expected result | Verification | Evidence |
| --- | --- | --- | --- |
| Command envelope | UUIDv4, exact millisecond UTC, Int64 revision, closed fields and canonical precondition validated | Positive fixtures and negative field/boundary tests | Contract test log |
| Replies | Accepted, already-applied, conflict, blocked and invalid remain distinguishable | Shared response/error fixtures and malformed status tests | Fixture manifest/test log |
| Consent | Disclosure hash/version and purpose grant dependencies explicit | Receipt/request shape tests; authorization stated as external | Fixture manifest/test log |
| Retry/generation | Immutable same-ID retries and generation mismatch represented | Fixture scenarios | Contract README/review |
| Schema subset | Unsupported schema features fail rather than silently validate | Validator self-tests | Test log |

## Data and security impact

Only synthetic payloads are stored. No secrets, credentials, provider requests or real health data. UUIDs, owner/generation fields and consent documents are validation inputs, never permission. This task adds schemas and fixtures; there is no deployed API or local store migration.

## Open items

Independent engineering review must accept envelope versioning and omitted payload scope. Full Swift/TypeScript/database compatibility follows P1/P2, not this Python harness. O002–O015 remain at their named gates. Phase advancement additionally requires root's actual mutation result strictly above 95%, every required P0 package verified, full toolchain and native-prototype evidence.

## Integration

Review and freeze shared schema fixtures before provider/consumer implementations. Extend additively with explicit aggregate payload schemas and migration/compatibility tests. Next eligible work is remaining P0 contract review; P1 prerequisites remain governed by the backlog.
