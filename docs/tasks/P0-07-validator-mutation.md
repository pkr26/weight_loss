# Task Brief — P0-07 planning-validator mutation verification

## Identity and outcome

- Task ID: P0-07-validator-mutation; work package P0-07, verification extension only.
- Owner: `/root/policy_preparation` / QA. Independent reviewer: LEAD `/root` and its assigned tooling reviewer.
- Baseline: current unversioned workspace; source hashes are captured by each mutation report.
- Product requirements verified: none. This tests planning-scope, evidence and dependency validation.

Broaden mutation verification to the existing `scripts/validate_plan.py` using all candidates from the frozen `python-ast-v1` operator set. Run the existing 20-test baseline, preserve the initial full result, investigate surviving mutations and add meaningful invariant/failure regressions until the complete kill rate is strictly above 95%. Never exclude/reclassify surviving mutants or select only convenient operators.

## Contracts and ownership

Read P0-07 acceptance, existing validator/tests, the root runner and quality-and-testing mutation requirements. User phase gate adds to all native/external acceptance. `phase_scope_complete` stays false.

Owned paths: `scripts/tests/test_validate_plan.py`, `config/mutation-plan.P0-existing-validator.json`, this brief, corresponding handoff and `evidence/P0-07-validator-mutation/`. Root owns production validator/runner/shared documentation/status. Report production defects to root before edits. Other agents' changes must remain intact.

## Inputs and evidence

Input is the canonical plan, source inventory, docs, evidence-path references and mutated validator. Output includes unmodified baseline, every first-order mutant/result, all source/test/declared-input hashes, tests for real rejected invariant violations, survivors and an exact scope-limited score. Invalid mutants, timeout, signals or infrastructure errors cannot count as kills. Mutation plans list deterministic test commands and readable input files.

## Acceptance, exclusions and risks

All existing tests pass before mutation. Final complete suite passes and all generated AST candidates run with no exclusions; rate is killed divided by killed plus survived and must be greater than 95%. Preserve initial and final artifacts and report any remaining survivors honestly. Tests must assert meaningful validator outcomes/failure messages, not mutation machinery details.

No application/backend/native/clinical behavior, approval or phase completion is established. No public/production operation, migration or live data is involved. Mutation runs use isolated temporary copies with synthetic planning records. Root integrates final evidence after independent review. P0-05/P0-06 native and source/user/accessibility blockers remain visible regardless of score.
