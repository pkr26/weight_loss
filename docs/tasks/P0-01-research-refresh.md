# Task Brief

## Identity

- Task ID: P0-01-research-refresh
- Work package ID: P0-01; bounded documentation corrections coordinated with P0-02/P0-03/P0-05
- Requirement IDs: complete parity inventory and related improvement traceability
- Owner and role: root / LEAD
- Independent reviewer and role: coverage_qa_review / QA; contracts_review / BACKEND
- Baseline: unversioned workspace inspected November 14, 2026; Git does not exist

## Outcome

Refresh official Zero iOS research and update the canonical documentation for the user's requirement: build a fasting application matching Zero's documented functionality, with the iPhone app first. Preserve free launch access and original assets. Identify changes since the October baseline without claiming inaccessible private behavior.

## Read first

README, status, decisions, implementation plan, P0-01 backlog package, workflow and all canonical domain specifications have been reviewed. Existing schemas are proposed v1 and remain unimplemented. No external policy approval is implied.

## Owned scope

- Owned paths: README.md; docs/; output/zero-feature-parity.json; evidence/planning/; scripts/validate_plan.py only for directly affected registry expectations.
- Shared paths: root is sole editor of backlog, status, decisions and contracts.
- Inputs: official App Store listing, Zero website/help articles, existing 83-feature inventory, read-only project audit.
- Outputs: dated source evidence, updated requirement/package/case mappings, current environment limitations, handoff.
- Failure behavior: record unavailable sources, contradictory public statements, unknown methods and absent credentials/devices explicitly.
- Exclusions: app implementation, paid walkthrough, provider purchases, production changes, publication, clinical/legal certification, HTML redesign.

## Acceptance and verification

| Requirement or control | Scenario and expected result | Test or review | Evidence location |
| --- | --- | --- | --- |
| Full parity scope | Every retained/new researched capability has an owner, acceptance criteria and a source; unknowns remain visible | Source review and structural validator | evidence/planning/2026-11-14-zero-research.json |
| iPhone first | Delivery order distinguishes the first phone milestone from complete ecosystem parity | Independent document review | docs/handoffs/P0-01-research-refresh.md |
| Honest status | No native requirement, test, clinical policy or provider integration is marked complete | Validator and state inspection | evidence/planning/validation.txt |

## Data and security impact

Documentation only; synthetic fixtures only. Newly discovered sensitive categories require canonical consent, logging, deletion and review contracts before implementation. No real user data, credentials or account access is used.

## Open items

O001–O014 remain subject to their existing gates. No signed-in Zero walkthrough exists. The current developer directory is CommandLineTools and xcodebuild cannot run. Record newly discovered review dependencies explicitly rather than inventing formulas.

## Integration

Research precedes specification updates, then requirement/package/verification links and validator output. Independent reviewers inspect the final documents. No schema migration runs because no app/backend exists. Next eligible work remains the bounded P0 contract/toolchain tasks.

## Later navigation clarification

After this source audit, the user explicitly chose to closely follow Zero’s navigation. D028 and [the navigation task](../tasks/P0-06-navigation-alignment.md) supersede the earlier four-tab assumption. This historical record does not establish native navigation verification.
