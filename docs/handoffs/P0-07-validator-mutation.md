# Task Handoff — P0-07 planning-validator mutation verification

## Identity and scope

- Task/work package: P0-07-validator-mutation / P0-07, bounded verification extension.
- Owner: `/root/policy_preparation` / QA; independent reviewer: LEAD `/root` and assigned tooling reviewer.
- Product requirements/runtime controls verified: none.
- This Markdown records the frozen test and execution scope. The actual final mutation result is authoritative only in `evidence/P0-07-validator-mutation/final-55-tests.json`; root must inspect that report and its input/source/test hashes before verifying the extension. No final score is predeclared in this document.

## Changes

Expanded `scripts/tests/test_validate_plan.py` from 20 to 55 tests: 25 additional isolated executable-validator scenarios and 10 focused schema/helper tests. New scenarios cover required/optional QA semantics, verified mandatory dependencies, complete valid structural fixtures, mandatory and optional cycles, unknown dependencies, bidirectional requirement/phase/roadmap links, inclusive role/QA-set boundaries, malformed/empty roadmap metadata, incomplete claims, empty handoffs, absent/malformed JSON, broken local links and contained repeatable report output. Synthetic completion fixtures are built only inside temporary test workspaces; they are never actual app, backend or qualified-review evidence.

Updated fixture copying to exclude `.build`, `.venv`, `node_modules` and existing transient/Git caches while retaining source, contracts, evidence and generated `.xcodeproj` directories needed by planning links. Added `config/mutation-plan.P0-existing-validator.json` with one existing-validator source and all `python-ast-v1` candidates. Its scope is explicitly incomplete for P0, with `phase_scope_complete: false`.

Production `scripts/validate_plan.py` and the root mutation runner were not edited by this task. No survivor is excluded, reclassified or removed from the final denominator. There is no schema/API/data migration.

## Actual checks and required final result

| Check | Actual result or authoritative location | Scope |
| --- | --- | --- |
| Original baseline | 20 tests passed; `evidence/P0-07-validator-mutation/baseline-20-tests.txt` | Planning-validator executable only |
| Initial full mutation run | 115/160 killed, 45 survived; 71.875%; 0 invalid/timeouts/infrastructure errors; `initial-20-tests.json` | Complete frozen operator candidates for existing validator; below user threshold |
| Expanded test baseline | 55 tests passed in 8.505 seconds; `expanded-55-tests.txt` | Added positive/invariant/failure coverage; no native behavior |
| Coverage response | Original survivor identities, test hash and added acceptance families in `coverage-response.json` | No survivor exclusion or final score claim |
| Final full160 execution | `final-55-tests.json` records the actual baseline, all mutant outcomes, source/test/input/plan hashes and summary | Must finish completely with kill rate strictly above 95%; a planned command is not a pass |

The initial run is diagnostic tuning evidence: LEAD was still integrating shared documentation/status during that run. Its complete160 operator results are preserved, but it is not used as final current-input gate proof. The final run must use the explicit metadata freeze below.

Final command: `python3 scripts/mutation_test.py --plan config/mutation-plan.P0-existing-validator.json --output evidence/P0-07-validator-mutation/final-55-tests.json --jobs 4 --timeout 60`. LEAD freezes every declared source/test/input before this command and keeps later review/results in separate unconsumed evidence paths so the report does not become stale. Root owns the metadata freeze and integration order. The final plan includes the current read-input closure; the report's exact hashes define what was tested.

## Interpretation and remaining blockers

The score is killed divided by killed plus survived. Exactly 95%, no mutants, stale hashes, failed baselines and incomplete runs cannot pass. Invalid mutants, timeouts, infrastructure errors or signals are never kills. Every surviving mutant remains in the denominator and must be disclosed. Root's runner excludes no survivors and uses comparison/membership/identity/boolean/arithmetic/Not operators; it does not cover string/numeric-literal changes, statement deletion or other languages.

A passing component score does not pass P0. This plan covers the existing Python planning validator only. The other new P0 tools have a separate mutation plan, and any native prototype/Swift implementation needs its appropriate native tests and mutation evidence. Missing Xcode/iOS execution, current-source route evidence, representative-user/accessibility findings, devices/entitlements and named clinical/provider decisions remain explicit at their owning gates. No P1–P8 advancement follows from this packet alone.

## Independent review and recovery

Root should inspect test intent and the actual final report, confirm all160 candidate results and zero unhandled/incomplete outcomes, verify hashes against the frozen files and record review in a separate evidence JSON. If a final survivor reveals a real uncovered invariant, add a meaningful regression, rerun the baseline and all candidates, and preserve the prior report. Never overwrite the initial 20-test result or change classifications to manufacture a pass.

No production validator change or dependency update is needed for these tests. No real health data, secrets, provider call, external message, native claim or production operation occurred. Continue from any remaining ready P0 work or exact external blockers. Root alone updates canonical backlog/status and decides the full phase gate using all required evidence.
