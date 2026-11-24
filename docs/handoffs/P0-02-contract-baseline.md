# Task Handoff: P0-02 contract baseline

## Identity and result

- Task: P0-02-contract-baseline; work package P0-02.
- Owner: contract_baseline / IOS-BACKEND engineering. Independent reviewer: root assigns separately.
- Result: implemented fixture-profile subtask, awaiting independent review and phase mutation evidence. This handoff does not transition the whole work package or phase.
- Baseline: `evidence/P0-execution/baseline.json`; no Git repository/build exists.
- Requirement/control IDs satisfied: preparatory P0-02 acceptance evidence only; zero native/product requirements or runtime security controls verified.

## Changes

`Contracts/v1/service.schema.json`, `manifest.json`, `openapi.json` and seventeen JSON fixtures specify the proposed shared v0.1.0 envelope/profile. Fixtures cover a reviewed early fast end, identical retry and predecessor dependency; accepted and already-applied responses; current-record conflict; content-free erased retry; rejected business statuses; disclosure-bound consent grant/revoke/receipt; and safe retryable/denied errors. `Contracts/README.md` records the partial profile and remaining aggregate/authorization obligations.

`scripts/validate_contracts.py` provides a standard-library, closed JSON Schema subset harness. It rejects unsupported constraints rather than dropping them, parses valid calendar instants with exact UTC-millisecond encoding, distinguishes booleans from integers, bounds revisions to Int64 and checks lowercase UUIDv4. Field diagnostics omit rejected values. `scripts/tests/test_validate_contracts.py` covers malformed types, bounds, nested ownership injection, erased snapshots, unknown fields/statuses, conflict IDs, unsafe fixture paths and privacy-safe failures. Review corrections remove the local-only medication-mode command from the remote enum, close trailing-newline key/hash acceptance, reject unsupported schema value forms/complex scalar definitions, and require resolved regular-file containment even through symlinks. Object-order uniqueness tests cover the initial surviving contract-harness mutant.

No canonical clinical formula, deployed route, persistence schema or native type changed. Result field naming is a proposed executable profile of the current canonical prose; root coordinates its decision and independent acceptance.

## Verification evidence

| Command or review | Environment/fixtures | Actual result | Evidence |
| --- | --- | --- | --- |
| `python3 scripts/validate_contracts.py` | Local Python standard library; synthetic v0.1.0 fixtures | 17 fixtures pass | `evidence/P0-02-contract-baseline/fixtures.txt` |
| `python3 -m unittest discover -s scripts/tests -p 'test_validate_contracts.py' -v` | Local Python; synthetic copied fixtures and direct validator calls | 38 tests pass | `evidence/P0-02-contract-baseline/tests.txt` |
| Cross-spec preparation | Architecture, lifecycle, security, product and QA docs | Boundary/profile choices and missing evidence recorded; independent review pending | `evidence/P0-02-contract-baseline/contract-review-preparation.json` |

Native/Swift/TypeScript/database interoperability, session ownership, consent enforcement, idempotent persistence and actual erasure were not run or implemented. Root owns mutation testing and records the actual result before phase advancement. A Python fixture result must not mark any end-to-end registry scenario passed.

## Remaining risks and blockers

- Aggregate payloads beyond selected `fast.end` and canonical result snapshots remain untyped placeholders. The generic envelope schema must never become production command acceptance.
- Full request authorization, dependency ordering/cycles, immutable sent envelopes, generation fences and replay/erasure suppression remain future runtime invariants.
- The OpenAPI file covers only consent request/receipt/error shapes; other canonical routes still need full schemas and compatibility fixtures.
- Independent engineering acceptance, Swift/TypeScript compatibility and all other P0 gate evidence remain required. O002–O015 retain their named clinical, provider, device, content and operational gates.
- No store/API migration occurs. Future schema evolution must be additive, reviewed with owning consumers and tested against shared fixtures.

## Integration and recovery

Root alone edits backlog, status, decisions and canonical specifications. Review this proposed fixture version before building provider/consumer adapters. Preserve synthetic privacy canaries as tests, never diagnostics. Re-run the two commands above after any fixture or evaluator edit and attach the root-owned mutation report.

## Next task

Independent P0-02 profile review and any requested corrections. Then complete remaining P0 contracts/toolchain/native-prototype evidence; only verified backlog prerequisites and a phase mutation score strictly above 95% permit dependent-phase advancement.
