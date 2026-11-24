# Task Handoff — P0-04 policy and content preparation

## Identity and result

- Task and work package: P0-04-policy-preparation / P0-04.
- Owner: `/root/policy_preparation`, engineering preparation for CLINICAL/CONTENT. Independent engineering preparation review by `/root/security_review` passed; no clinical/legal qualification is claimed. Root retains final package-state integration.
- Result: preparation artifacts and structural checks passed; independent engineering preparation review passed. Root records the canonical package state and any remaining LEAD/CONTENT review scope.
- Baseline: `evidence/P0-execution/baseline.json`; no Git repository or native build exists.
- Requirement/control IDs satisfied: no product requirement or runtime security control verified. P0-04 preparation acceptance is the only proposed completion scope.

## Changes

`Resources/Clinical/availability.preparation.v1.json` records the unresolved clinical/editorial gates, unknown eligibility and explicit unavailable result without numeric fallback. Recovery invariants preserve the ability to end an existing fast and use suitable non-fasting manual tools. This is a resource specification, not integrated app logic.

`Resources/Clinical/review-dossiers.preparation.v1.json` prepares O002/O003/O004/O015 with owner roles, candidate inputs, review questions, unavailable behavior, downstream packages/QA IDs and required qualified evidence. The O004/O015 feasibility assessments remain undetermined; there is no model, half-life, stage threshold, formula or invented reviewer. Rejection remains a valid qualified-review outcome and leaves the mandatory feature gap visible pending an explicit scope decision.

`Resources/Clinical/approval-evidence.template.v1.json` lists future exact-version/hash/qualification/signed-artifact evidence requirements. Its fields are intentionally unfilled; file existence cannot grant approval. No loader or validation of actual signed evidence is implemented here.

`Resources/Content/inventory.preparation.v1.json` gives twelve original outlines spanning article/audio/video, canonical requirement/roadmap traceability, roles, clinical dependencies, accessibility deliverables and update/retirement triggers. No external assets are selected, no substantive health source is fabricated, and nothing is published. `Resources/Content/production-checklist.md` defines research, rights, claim review, captions/transcripts, native QA, publishing and withdrawal. `Resources/README.md` states the limits and commands. `Resources/Review/test_preparation.py` contains structural resource acceptance tests only.

No canonical contract, database, app store, API or migration is changed. Root owns shared decisions/backlog/status integration.

## Verification evidence

| Command or review | Environment and fixtures | Actual result | Evidence |
| --- | --- | --- | --- |
| `python3 -m unittest discover -s Resources/Review -p 'test_*.py' -v` | Local Python; synthetic policy/content preparation only | 14 tests passed | `evidence/P0-04-policy-preparation/resource-tests.txt` |
| Resource hashes and traceability capture | Exact committed JSON/Markdown/test files; no private health data | Captured versioned preparation scope, hashes and explicit gaps | `evidence/P0-04-policy-preparation/preparation-evidence.json` |
| Independent engineering preparation review | `/root/security_review` inspected files and re-ran 14 tests | Passed preparation scope; no blocking findings or qualified approval | `evidence/P0-03-threat-review/P0-04-independent-review.json` and `P0-04-independent-tests.txt` |

No native app, policy loader, device, cloud enforcement, clinical model or real educational media was tested. These resources contain no runtime algorithm to mutate; root's executable P0 tooling mutation suite has separate evidence and cannot be inferred from the resource tests.

## Remaining risks and blockers

O002/O003 require qualified signed policies before affected live eligibility/target/scoring behavior. O004 needs independent intended-use/model validation and a responsible uncertainty/claim determination, or an explicit scope decision. O015 needs audience/tracking/symptom/regulatory/privacy approval before affected real-user medication flows and separate drug-specific estimate evidence. O009 requires named final authors/reviewers, source/claim register, asset rights, media/captions/transcripts, dates and native tests. The outlines do not close those live capabilities.

A future runtime loader must verify exact approved artifacts, input scope and withdrawal/current-review state and fail closed. Sensitive safety answers and medication context cannot enter ordinary AI, social projections or shared surfaces. No user data is introduced by this task. There is no schema migration or deployed rollback to perform; removing preparation files does not resolve or remove mandatory requirements.

## Integration and next task

Root should review preparation completeness, record independent findings, attach the exact evidence and handoff to P0-04, and leave clinical/editorial decisions unresolved. Other P0 work, particularly P0-05 toolchain and P0-06 native/user/accessibility prototype evidence, remains necessary before phase advance. Do not begin P1 from this handoff alone. The next eligible P0 action is independent preparation review or resolving the existing toolchain/prototype prerequisites; later qualified policy/content production follows the dossiers.
