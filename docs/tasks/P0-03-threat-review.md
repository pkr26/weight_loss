# Task Brief: P0-03 threat and data-flow review

## Identity

- Task ID: P0-03-threat-review; work package: P0-03.
- Requirement/control IDs: SEC-001, SEC-002, SEC-003; supporting review of SEC-004–038 and ST-01–25.
- Owner: `/root/security_review`, SECURITY engineering documentation review.
- Independent reviewers: LEAD `/root` plus IOS/BACKEND review assigned by LEAD.
- Baseline: [workspace hashes](../../evidence/P0-execution/baseline.json), November 14, 2026. No Git repository or native build exists at task start.

## Outcome

Produce an auditable map of every specified sensitive-data route, its purpose and recipient, controls and deletion route. Identify actual specification gaps and the evidence needed to close security gates without claiming controls are running.

## Read first

README, project status, decisions, phase plan, P0-03 backlog, agent workflow, then architecture, data/sync, security/privacy, product/design and quality/testing specifications. Canonical contracts are proposed v1; D001–015, D018–023, D027–031 govern the review. P0-03 has no prerequisite packages.

## Owned scope

- `docs/reviews/P0-03-data-flows.md`, this task brief, `docs/handoffs/P0-03-threat-review.md`, `evidence/P0-03-threat-review/`.
- LEAD retains shared specifications, decisions, backlog and status; proposed changes are sent to LEAD.
- Inputs: canonical specifications and existing evidence. Outputs: review findings, data/recipient matrix, evidence manifest and bounded cross-check results.
- Missing provider, territory, deployment and physical-device evidence remains unavailable, never a passing default.
- Excludes application/backend implementation, live legal research or advice, qualified clinical review, production access, account changes, publication and third-party contact.

## Acceptance and verification

| Requirement/control | Scenario and expected result | Review/check | Evidence |
| --- | --- | --- | --- |
| SEC-001–003 | Trace meal and journal creation through export/withdrawal/deletion; every copy has an owner and route. | Canonical-specification trace and matrix review. | `evidence/P0-03-threat-review/review.json` |
| P0-03 criterion 1 | Every specified sensitive flow has purpose, category, recipient, protection, consent and deletion boundary. | Enumerated flow register including credentials, jobs, history, support and backups. | `docs/reviews/P0-03-data-flows.md` |
| P0-03 criterion 2 | External dependencies have accountable roles and exact affected gates. | Decision/gate/control-reference cross-check. | `evidence/P0-03-threat-review/cross-checks.json` |
| Failure case | A vendor feature description or absent runtime evidence cannot close SG1–SG5. | Explicit unverified evidence findings and gate table. | `evidence/P0-03-threat-review/review.json` |

This documentation task adds no executable production logic; its cross-checks are structural, not mutation or runtime security tests. The phase's new executable tooling still needs the user's strictly-above-95% mutation gate under LEAD ownership.

## Data and security impact

Synthetic planning metadata only. No health records, credentials, request bodies, account changes or actual transfers. No migration, retention job, permission or consent is changed.

## Open items

O005/O006/O007/O008/O011/O012/O014/O015 require provider, territory, toolchain, device and qualified-review evidence at their stated gates. SG0 preparation can identify their owners; it does not resolve them. Full P0 also requires P0-05 reproducible toolchain and P0-06 current native prototype/user/accessibility evidence.

## Integration

LEAD reviews this packet, reconciles any proposed canonical change and updates the backlog only after independent review. No migration or rollback is needed; remove/revise documentation additively while preserving historical evidence. Next eligible work is remaining P0 contract/toolchain/prototype preparation, not an automatic phase advance.
