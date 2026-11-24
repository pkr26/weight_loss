# Task brief: product audit and staged roadmap

## Identity

- Task/work package: P0-07-product-roadmap / P0-07.
- Owner: LEAD / root; delegated product, contract and QA editors are recorded in status.json.
- Review: independent cross-review by agents other than the author of each document group; no clinical/legal qualification is claimed.
- Date: November 14, 2026.
- Baseline: documentation-only workspace, no Git repository or native application. Existing user files were inspected and a temporary local baseline copy captured for focused diff review.

## Outcome and authorization

The user requested updating the project files clearly according to the preceding twelve-feature audit. Specify all recommendations and fix audit findings. Preserve all 91 baseline requirements, 18 existing improvements, free access, source-aligned navigation and clinical/privacy gates. New workflows are concrete candidate extensions with promotion criteria; they are not silently added to the launch barrier or claimed implemented.

## Read first

Read README, status, decisions, implementation plan, P0-07 in backlog, agent workflow and the canonical product/data/security/QA specifications. D029–D031 record the accepted planning changes. Backlog planning schema becomes 1.2.0; native record/API schema versions are unchanged because none is deployed. The input workspace copy and final changed-file fingerprints are recorded in the evidence packet.

## Scope

Root owns README, decisions, phase plan, backlog/status, sources, this brief, the handoff and evidence. Product editor owns product-and-design.md and product-roadmap.md. One contract editor owns architecture.md, data-and-sync.md and security-and-privacy.md. QA editor owns quality-and-testing.md, agent-workflow.md, validate_plan.py and its regression tests. Exact claims are in status.json; coordinate changes through root.

Inputs: prior audit, canonical specifications, P0-02/P0-03/P0-06 outstanding reviews and public sources already inspected during the audit. Outputs: twelve traceable roadmap records, expanded existing acceptance criteria, candidate contracts, local/cross-device task separation, stronger evidence validation and independent review artifacts.

Exclusions: native/backend implementation, live data, production changes, new paid services, physiological algorithms, clinical/legal approval, current Zero tab-order assumptions and changes to historical source/HTML evidence.

## Acceptance and verification

| Requirement or control | Scenario and expected result | Check | Evidence |
| --- | --- | --- | --- |
| Existing 91 baseline and 18 improvement IDs | IDs and mandatory release barrier retained | Planning validator | evidence/P0-07-product-roadmap/validation.txt |
| Roadmap R01 through R12 | Every recommendation has classification, owner, dependencies, behavior and acceptance | Independent product/contract review | evidence/P0-07-product-roadmap/ |
| account.export, enh.local_guest, SEC-026 | Consent receipts and derived-value scope consistent; restore does not authorize cloud consent or revive deleted generations | Contract review | evidence/P0-07-product-roadmap/ |
| Package evidence integrity | False implemented state without evidence/handoff rejected | Validator regression tests | evidence/P0-07-product-roadmap/validator-tests.txt |
| Documentation truthfulness | No native completion, clinical approval or source-order evidence invented | Independent QA review | evidence/P0-07-product-roadmap/ |

## Data and security impact

No user records or databases are changed. Proposed additions affect recipe versions, capture drafts, import/restore staging, experiment review and report export contracts. These remain specifications; any later schema/API change must be additive and undergo migration and authorization tests. Keep health data out of iCloud and diagnostic logs. Existing consent, account generation and deletion rules remain authoritative.

## Open items

O001 through O015 remain unresolved at their existing gates. Current Zero ordering, native prototype testing, toolchain proof, qualified clinical review, real export samples, provider terms and actual food benchmarks are not supplied by this documentation task. Candidate features remain unavailable until promoted, implemented and verified.

## Integration

Integrate domain contracts before consumers, reconcile root backlog/QA mappings, run validator plus regression tests, then independent cross-review. Complete only the documentation package when its evidence passes. Leave P0 and all native requirements open. Next eligible preparation: P0-02/P0-03/P0-04/P0-05; P0-06 continues its prototype/evidence work.
