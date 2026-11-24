# Task handoff: product audit and staged roadmap

## Identity and result

- Task/work package: P0-07-product-roadmap / P0-07.
- Owner: LEAD / root, with product_audit (product), trust_technical_audit (shared contracts), and roadmap_evidence_audit (QA/validator).
- Result: verified for documentation and planning-tooling only after independent review; P0 remains in progress and all native requirements remain unverified.
- Baseline/resulting commit: no Git repository exists. A temporary baseline copy and changed-file hashes support focused review; no commit/build is claimed.
- Requirement impact: all 91 baseline and 18 improvement requirements remain not_started. R01–R12 are twelve roadmap items with 48 acceptance definitions, not new verified native requirements. No clinical/security control is certified by this handoff.

## Changes

The product promise now emphasizes useful appropriate routines, familiar-food convenience, schedule adaptation, constructive return and understandable data. Seven upgrades deepen existing requirements; five candidate workflows have explicit promotion gates outside the current mandatory launch barrier. English launch and source-aligned base destinations remain unchanged. Exact current Zero ordering and the native prototype remain P0-06/O013 work.

| Changed paths | Purpose |
| --- | --- |
| README.md; docs/product-roadmap.md; docs/product-and-design.md | Clear entry guide, twelve prioritized definitions, 48 acceptance criteria, upgraded journeys and explicitly candidate screens. |
| docs/architecture.md; docs/data-and-sync.md; docs/security-and-privacy.md | Single-owner module/data contracts; reconciled consent/derived export scope; candidate recipe, capture, import/restore, meal-planning and report boundaries; existing shared-context/read-model improvements. |
| docs/decisions.md; docs/implementation-plan.md; docs/backlog.json; docs/status.json | D029–D031, roadmap mapping, package states and P3 local/cross-device split. 63 packages, 133 QA scenarios, 25 security scenarios and 38 controls. |
| docs/quality-and-testing.md; docs/agent-workflow.md | Eight added current-scope QA cases, separate candidate scenarios, multiweek research protocol, free-AI operating envelope and promotion/evidence workflow. |
| scripts/validate_plan.py; scripts/tests/test_validate_plan.py | Completion evidence/handoff checks, roadmap ownership/count/scope validation and negative regression fixtures. |
| docs/sources.md; docs/zero-ios-research.md | Supplemental public workflow references and current-versus-historical package-count clarification; historical source inventory remains unchanged. |
| docs/tasks/P0-07-product-roadmap.md; this handoff; evidence/P0-07-product-roadmap/ | Ownership, actual commands/results, independent reviews, changed-file record and remaining gates. |

Existing IDs affected include fasting.edit_active_start, fasting.backfill, fasting.edit_completed, account.export, account.cloud_sync, safety.eligibility, food.photo, food.text, progress.correlation_charts, account.language_preferences and enh.adaptive_week/shared_context/comeback/tracking_modes/weekly_consistency/weekly_review/estimate_uncertainty/meal_memory/privacy_center/budget_controls/local_guest. Exact forward/reverse assignments are in backlog.json; the competitor inventory is unchanged.

P3-06 owns local corrections and P3-07 local device evidence. P3-03 integrates cross-device conflict behavior; P3-05 retains complete verification. New local packages do not depend on account/sync completion, but do require the native/local persistence foundation, including the local backend test harness. Every P10 path still reaches all mandatory packages. No completed local milestone can stand in for full native/sync evidence.

## Verification evidence

| Command or review | Environment and fixtures | Actual result | Evidence |
| --- | --- | --- | --- |
| python3 scripts/validate_plan.py | Current documentation workspace; no native app | PASS; structural validation only (see persisted counts/results) | [Validation](../../evidence/P0-07-product-roadmap/validation.txt) |
| python3 -m unittest discover -s scripts/tests -v | Isolated copies of real documentation; deliberately invalid variants | PASS:20 regression tests; planning-validator tests only | [Regression results](../../evidence/P0-07-product-roadmap/validator-tests.txt) |
| Independent product/plan review | Reviewer did not author product/root document group | Resolved findings and final disposition recorded | [Product/plan review](../../evidence/P0-07-product-roadmap/product-review.json) |
| Independent contract/dependency review | Reviewer did not author the three domain specifications or root dependency changes | Scope and limitations recorded | [Contract review](../../evidence/P0-07-product-roadmap/contract-review.json) |
| Independent QA/validator review | Reviewer did not author quality/workflow/validator changes | Scope and limitations recorded | [QA review](../../evidence/P0-07-product-roadmap/qa-review.json) |

The final evidence packet identifies actual commands, review agents, results and relevant file hashes. HTML was not rerendered because historical concepts were not changed. No native build, simulator/device test, backend integration, food-model evaluation, real export import, migration, participant study, production operation or qualified clinical/legal review was performed.

## Remaining risks and blockers

O001–O015 retain their existing unresolved gates. In particular: P0-05 must establish current Xcode/toolchain availability; P0-06/O013 must obtain current ordering and native/user/accessibility evidence; O002/O003/O004/O015 require qualified health policy/model review; O005/O006/O012 require real-data/provider/operating/privacy clearance. The multiweek study and operating scenarios are specified, not conducted or funded by this task.

R02/R03/R04/R08/R09 remain candidate extensions. No Zero import compatibility, encrypted backup, speech provider, universal language support, report delivery or new callable endpoint is promised. Guest device-replacement/archive provenance, any protected portable format, remote audio consent and exact format/size limits require their documented promotion/contract reviews. Candidate local activation is atomic; later cloud delivery uses existing per-command acknowledgements and may be pending. Known deletion/generation fences remain authoritative; externally retained copies cannot be guaranteed recognizable or remotely erased.

## Integration and recovery

No user data, database, application migration or deployed API was changed. Planning metadata schema advances to 1.2.0. Future record/API additions must be additive, preserve historical recipe/meal snapshots, and include authorization, consent, generation, migration and rollback fixtures before implementation. Existing export is explicitly portable unencrypted ZIP/JSON; it is not a verified restore service. Reports and derived exports must not reveal excluded categories or erased input through caches.

The original research inventory, historical HTML/QA, and prior evidence packets were preserved. Review fixes clarified remote-audio consent, stale report invalidation and exact roadmap requirement mappings. Root coordinated all shared files; final active claims are released after completion. Roll back a documentation defect with focused edits, not deletion of unrelated work or historical evidence.

## Next task

P0-02 contract freeze and P0-05 toolchain verification are eligible in parallel with P0-03/P0-04 preparation; P0-06 continues current navigation prototype/evidence work. Start from README, status, decisions and the selected package. P0 remains in progress; all 109 native requirements remain not_started and implementation_verified_requirements stays zero.
