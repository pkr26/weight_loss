# Agent Execution and Handoff Workflow

An implementation agent should be able to choose a bounded task, understand its contracts, change the owned paths, prove the required behavior, and leave the next agent an accurate record. Use this workflow with [AGENTS.md](../AGENTS.md), the [phase plan](implementation-plan.md), and the canonical [backlog](backlog.json).

## Sources of truth

| Information | Canonical location |
| --- | --- |
| User scope and universal repository rules | AGENTS.md, with current user instructions taking priority |
| Accepted decisions and unresolved policy choices | decisions.md |
| Phase order, roles, completion gates | implementation-plan.md |
| Work package owner, dependencies and state | backlog.json |
| Roadmap classification, dependencies and promotion metadata | backlog.json product_roadmap, with behavior/acceptance definitions in product-roadmap.md |
| Phase gate state, active claims and external dependencies | status.json |
| User behavior, navigation and native visual specification | product-and-design.md |
| Modules, types, platform boundaries and technology | architecture.md |
| Schemas, API/command contracts, sync and deletion | data-and-sync.md |
| Security controls and privacy policies | security-and-privacy.md |
| Test cases, performance targets and release evidence | quality-and-testing.md |
| Competitor observation and source limitations | ../output/zero-feature-parity.json |

Do not maintain another copy of work-item state in a task narrative. Handoffs record evidence and context; the backlog records the current state. Do not edit a source-evidence record to make implemented behavior appear to match it.

### Roadmap proposals and promotion

The [product roadmap](product-roadmap.md) is specification and proposal planning metadata, not a second implementation-state registry. `existing_scope_upgrade` records sharpen named existing requirements; their acceptance IDs are linked from those requirements and verified through the canonical packages and QA registry. `candidate_extension` records describe additional workflows and have `launch_required: false`. A candidate's dependency on a mandatory package does not make the candidate mandatory. `specified` with `implementation_state: not_started` describes the present documentation state and never means code exists.

To promote a candidate, the lead records a decision covering the user benefit/evidence, release scope, owner/reviewer, effort and external dependencies, then assigns new stable implementation requirement IDs, packages, canonical contracts, migrations and QA/security ownership. Update the roadmap metadata, requirement links, phase dependencies, counts, validator schema and status together. Do not manufacture a requirement by merely renaming a `CAND-*` test or silently adding a feature to the launch barrier. Deferred ideas remain visible as proposals; existing mandatory parity is preserved unless the user explicitly changes it. Future roadmap states require documented schema evolution so the validator and workflow remain aligned.

Local phone subtasks may establish durable correction and device behavior before cloud conflict integration is ready. Keep their acceptance and evidence bounded; they do not verify the full cross-device parent or bypass the public release dependency barrier. Use the local/cross-device packages in the phase plan rather than inventing a competing completion ledger.

## Select and prepare a task

1. Read project status and current decisions. Within the current development phase, identify a ready package or an actionable gap in a blocked package. Check the actual criteria, dependencies and evidence.
2. Read its requirement IDs, acceptance criteria, specifications and tests. Identify dependencies that require a human qualification, external account, entitlement, provider approval or actual device.
3. Split a large package into a small task with one main outcome, clear owned paths and an integration boundary. A package can take multiple tasks; it is not verified until their combined acceptance criteria pass.
4. Write a task brief using [the task template](templates/task-brief.md). Include the exact contract version and baseline commit once Git exists.
5. Claim the task and paths through the lead. Record a claim in `status.json` and change the work package to `in_progress` in `backlog.json` when its dependencies are verified. Under D048, a local component may be active while its parent package awaits phase acceptance. The brief names the component's ready implementation dependencies and any outstanding acceptance criteria. Each file has one current editor.
6. Confirm tools and safe test environment with the documented doctor checks. Do not use real health data to reproduce an issue.

If no task is ready, inspect prerequisite evidence and help resolve a bounded dependency. Record a specific blocker rather than guessing a clinical formula, inserting a fake provider response, or calling a partial UI complete.

## Task brief requirements

Every task brief names:

- Work-package and subtask ID; one owner and review owner; role(s).
- Desired observable outcome and affected requirement IDs.
- Current baseline, relevant decisions and canonical contract sections.
- Owned files or path prefixes; shared files requiring coordination.
- Required inputs, outputs, errors, state transitions and migration implications.
- Acceptance scenarios, including a relevant failure path.
- Tests and real-device or external evidence required to verify it.
- Explicit exclusions so another agent does not duplicate or expand the work.
- Any unresolved decision and the specific acceptance criterion it blocks.

Use requirement IDs in commits and test descriptions where useful. Avoid making code depend on competitor-specific names; the source ID is traceability metadata, not the public product's domain language.

## Implement within a boundary

Start with a testable domain invariant or accepted interaction contract. Keep domain behavior separate from platform adapters and presentation. Extend the canonical interfaces when needed rather than defining a competing model in a feature screen.

Use synthetic fixtures that include ordinary, empty, sparse, corrupt, conflicting, out-of-order, retry and deleted data. Use injected clocks, time zones, calendar and UUID generation where relevant. Model unavailable services explicitly; a stub that always succeeds is a development tool, not completion evidence.

Keep diffs focused. An unrelated formatting sweep, new analytics SDK, different authentication framework, or architectural rewrite needs a separate task and decision. Do not weaken actor isolation, database authorization, data protection, eligibility or verification requirements to make the feature appear finished.

When a feature spans client and server, agree on its request and response fixtures before implementing the dependent components in order. Validate the same fixture against Swift decoding, TypeScript validation and database behavior. Preserve additive compatibility unless a recorded migration changes the contract.

## Parallel agents and shared work

The lead may delegate the active component, independent code review, independent testing and read-only investigation. Each delegation includes a package or subtask ID, owned paths, dependencies, expected output, tests and a finish condition. Read-only investigation can proceed alongside implementation. Use separate reviewers and testers for the same frozen revision. Both must give green verdicts on that revision before another component enters implementation.

Once Git exists, use an isolated worktree/branch for each task when practical. The lead records the integration order. Rebase or merge within the accepted workflow, inspect conflicts, preserve unrelated changes, and re-run affected checks. Do not use destructive Git operations to recover from a coordination mistake.

For a shared contract change:

1. Name the mismatch and affected callers.
2. Propose a minimal compatible change in the canonical specification.
3. Obtain domain-owner review within the authorized work. Clinical/security policy changes still require their designated review evidence.
4. Add shared fixtures and compatibility/migration tests.
5. Implement provider before consumer when possible, then integrate consumers.
6. Update the decision register, backlog and handoff together.

## Verification levels

| Level | What it proves | What it does not prove |
| --- | --- | --- |
| Documentation validation | IDs, dependencies, links and requirement assignments are structurally consistent. | Runtime or native product behavior. |
| Unit/domain tests | Pure invariants, calculation rules, state transitions and deterministic policy behavior. | Framework, database or device integration. |
| Adapter/integration tests | Persistence, authorization, API/SQL behavior, migrations, decoding and synchronization. | Real permission, background or hardware behavior unless actually exercised. |
| Native UI tests and snapshots | Stated navigation, interactions and rendering in the named configuration. | Clinical validity, all devices, cloud security or sensor accuracy. |
| Real-device tests | Platform behavior on the recorded OS/hardware/permission/network state. | Other configurations or health effectiveness. |
| AI evaluation | Performance on the versioned fixture set with the named provider/model/configuration. | Accuracy on every meal, safety under all future model changes, or biological measurement. |
| Qualified review | The specific policy/content/claim within the reviewer's scope and version. | General legal or clinical certification of the whole product. |

Record command, environment, date, build/commit, fixtures, results, relevant metrics and reviewer. A planned command is not a passed test. A screenshot should show synthetic data and the state it verifies. Native requirements need native evidence; earlier HTML concepts cannot satisfy them.

The backlog's verification registry assigns every full QA/security scenario and control to contributing packages and a final review package. A package's case IDs describe coverage it contributes to; they do not require a cross-feature scenario to finish before its later features exist. Verify the bounded package criteria with actual component evidence, keep the full scenario pending, and repeat the complete case once its dependencies exist. A fixture-only result cannot set an end-to-end registry case to passed. P10 independently reconciles all full-case evidence.

## Standard command interface

P1 implements the following entrypoints. Until the scripts/Makefile exist, these are required interfaces rather than commands that already work:

| Command | Required behavior |
| --- | --- |
| `make doctor` | Verify the pinned Xcode/SDK/tool versions, required runtimes, dependency locks and safe local backend configuration. |
| `make bootstrap` | Install/resolve only pinned development dependencies without production credentials; generate local configuration templates. |
| `make generate` | Reproduce Xcode projects from reviewed XcodeGen configuration. |
| `make lint` | Run pinned Swift formatting/lint and TypeScript formatting/type/static checks. |
| `make test-domain` | Run pure domain and policy tests with deterministic fixtures. |
| `make test-ios` | Run the declared simulator schemes and native UI/integration tests; select a verified runtime explicitly. |
| `make test-backend` | Run migrations, SQL/pgTAP, gateway and API-contract tests against an isolated local test backend. |
| `make test-security` | Run the repeatable negative authorization, consent, secret scanning and lifecycle suites; identify manual tests still required. |
| `make audit-deps` | Report pinned dependencies, licenses, vulnerability findings and relevant SDK privacy requirements. |
| `make plan-check` | Run `python3 scripts/validate_plan.py`. |
| `make check` | Run the appropriate combined local presubmit checks and report any intentionally separate device/external suites. |

Scripts must fail on errors and return a nonzero exit status rather than merely print warnings. CI must call the same entrypoints, pin actions by immutable revision, separate untrusted pull-request checks from secrets/signing, and retain bounded synthetic-data evidence. Device tests and provider reviews can be separate jobs with visible results.

## State transitions and evidence

- `planned` → `ready`: dependencies verified, brief/contracts available, no unbounded implementation decision.
- `ready` → `in_progress`: owner and paths claimed.
- `in_progress` → `implemented`: code merged or ready for integration, implementation tests pass, known gaps recorded; evidence files and a handoff exist at the recorded paths.
- `implemented` → `verified`: separate independent code review and testing pass on the same final revision, with all phase-due acceptance evidence. Deferred physical cases stay pending in the [P10-03 ledger](deferred-device-verification.md).
- Any unfinished state → `blocked`: identify the blocked criterion, dependency/decision ID, owner, attempted resolution and independent work that remains possible.
- `blocked` → `ready` or `in_progress`: evidence shows the blocker resolved; do not silently erase its history.

Do not mark a feature verified because its owning package is almost complete. A requirement with several work packages is verified only when all relevant acceptance criteria and reviews pass. The public release gate stays open while any mandatory requirement or release control is incomplete.

The planning validator requires existing evidence and handoff files for both `implemented` and `verified` packages. File existence checks cannot prove their contents, code quality or reviewer independence: review the actual commands, build/fixtures, results and unresolved criteria. A documentation-only package can be verified for its own acceptance without verifying any native requirement. Run `python3 scripts/validate_plan.py` and `python3 -m unittest discover -s scripts/tests -v` after validator or roadmap-schema changes; its regression suite uses isolated copied fixtures and does not run native/backend tests.

## Handoff and review

Use [the handoff template](templates/handoff.md). Place completed handoffs at `docs/handoffs/<task-id>.md`; place evidence under `evidence/<task-id>/` when generated. Do not commit large private test recordings, credentials, real health data or unrestricted diagnostic archives.

The reviewer checks the requirement and failure cases before implementation details. For security-sensitive code, review caller identity, ownership, data generation, consent, revocation, storage policy and logs. For clinical behavior, verify the policy version and reviewer evidence. For UI, review actual native states, not just the happy-path screenshot.

After independent review and testing, update the package state and evidence references. Record partial and failed phase evidence in status with its actual scope and result. Mark a phase from P0 through P9 passed after every mandatory nonphysical criterion and the complete phase mutation gate pass. P10 also requires the actual P10-03 physical-device results and their independent verification. A handoff identifies the next eligible work and the authorization or external evidence still due.

## Pauses and context recovery

Before a long interruption, record the task ID, current branch, changed paths, latest command results, remaining acceptance criteria, active contracts and blockers. On resuming, read the files again and inspect actual workspace changes. Do not assume a task finished because an old message says it was being tested.

Keep the user's full objective and free/full-scope constraints in the recovery note. Treat a new message as steering the ongoing work unless it explicitly replaces or cancels it. Continue independent authorized work while a genuinely required external answer or review remains pending.

## Operational and production boundaries

Use local/synthetic environments for development and CI. Before any database reset, destructive migration or deletion test, verify the target through a script-level guard; abort if it is not the approved test environment. A console label alone is insufficient.

Production deployment, service purchase, public publication, App Store submission, contacting third parties and real-user data changes are concrete actions requiring the authorization appropriate to the actual request. Prepare reviewable code, migrations, rollback steps, evidence and cost implications first. Do not add repeated approval prompts to routine reversible work already authorized by the user.
