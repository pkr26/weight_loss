# Task Brief

## Identity

- Task ID: P0-05-toolchain
- Work package ID: P0-05
- Requirement IDs: none; prerequisite tooling only
- Owner and role: /root, IOS/LEAD
- Independent reviewer and role: security_review, BACKEND/QA engineering review
- Baseline: [workspace hashes](../../evidence/P0-execution/baseline.json); no Git repository

## Outcome

Reproduce the environment check, record available and missing tools without treating
Command Line Tools as Xcode, and enforce the user's phase sequence and mutation
kill rate strictly greater than 95%. The full P0-05 package remains open until
native SDKs, exact dependency/CI locks and verified compatibility exist.

## Read first

README, status, decisions D003–D007/D021–D023 and O008/O011/O014,
implementation plan P0, backlog P0-05, agent workflow, architecture section 2,
data-and-sync v1, security controls SEC-001–SEC-007, product design and quality plan.

## Owned scope

- Paths: `scripts/doctor.py`, `scripts/mutation_test.py`, `scripts/phase_gate.py`,
  their unit tests, `config/`, this brief, corresponding evidence/handoff,
  and `docs/phase-execution.md`.
- Root alone integrates `docs/status.json`, `docs/backlog.json`, decisions and
  shared plan updates; delegated scopes are recorded in status.
- Inputs: observed local tool versions, canonical backlog, versioned test/mutation
  reports and current source hashes. Outputs: safe JSON reports and nonzero failure
  exit codes. No tool auto-installs, global developer-directory changes or network
  credentials.
- Exclusions: app scaffolding (P1), feature code (P2–P8), publication, production,
  clinical approval, invented CI/tool locks or native build success.

## Acceptance and verification

| Criterion | Scenario | Evidence |
| --- | --- | --- |
| Exact environment | Real tool probes and SDK lookup; missing Xcode fails | `evidence/P0-05-toolchain/doctor.json` |
| Honest phase barrier | Unverified package or missing evidence blocks advancement | Python unit tests and phase report |
| Strict mutation gate | 95% fails, greater than 95% passes only with real killed mutants; empty/stale/incomplete runs fail | Python boundary/negative tests and mutation reports |
| Runner isolation | Original sources unchanged; baseline failure aborts; timeout/invalid mutant cannot count as killed | Runner tests, source hashes and independent review |

## Data and security impact

Use only synthetic fixtures and allowlisted version commands. No app health data,
tokens, provider secrets or network destinations. Temporary mutant workspaces are
outside the repository and cleaned. There is no store/API migration.

## Open items

The December 2 reference host has full Xcode 27.2 build 27B52 and completed
native simulator evidence. D022 still requires verified CI availability,
exact locks and compatibility. P0-05 requires applicable license/SBOM
triage and transitive review under SEC-033. The retained OCI signature
and recursive Nix source investigations have their recorded bounded
scope. Each outstanding licensing issue must identify the dependency,
actual use, available evidence and applicable obligation. Reproducible
signed release evidence and final security review are due at P10.
Production bootstrap and build CI are owned by P1-06. Representative-user
and applicable simulator accessibility evidence remain open at P0-06.
O002/O003/O004/O009/O015 qualified review and
provider/device gates remain required at their named later phases.

## Integration

Run unit and contract tests, mutation-test new executable P0 tools, independently
review reports, then evaluate P0 without changing later package state. No phase
advance occurs merely because component tooling passes.
