# Fasting and Food App Implementation Playbook

This project plans a free public iPhone app with the documented capabilities of Zero Core and Zero Plus, original visual design, deeper personalization, and a substantial achievement system. It includes a planned Apple Watch companion. The product has no chosen public name yet.

The repository contains research, interface concepts, implementation specifications, a work backlog, executable P0 contract/verification tools and an isolated synthetic SwiftUI navigation study. It does not contain a verified native product app, deployed backend, production accounts or completed iOS UI/device tests. The 91 researched feature requirements are a public-source baseline; proprietary formulas and the complete private Zero catalog remain outside the evidence available so far.

Implementation through P8 is now requested, with phase-by-phase tests and a mutation kill rate strictly greater than 95% before advancement. See the [execution plan](docs/phase-execution.md). P0 work has started with shared synthetic contract fixtures, independent security/policy preparation reviews and executable verification tooling. P0 remains open for toolchain and native interaction evidence; passing Python tests does not permit a phase skip.

The [navigation study source](Prototypes/Navigation/README.md) includes typed routes,
draft/focus handling, local-only optional Meds controls and an explicitly provisional
layout chooser, fixed disrupted/return/non-fasting previews and explicit data
examples. Its Foundation model and minimal UI-dismissal receipt store pass 46 CLI
scenarios with 80,644 assertions. Only a version, opaque study generation and
dismissal flag are stored; no health record or draft is persisted. The generated
prototype project and parsed SwiftUI source have not
built or run on iOS. Command Line Tools lacks the required SwiftUI/test framework
and macro resources. No durable tracking, app feature or native accessibility
acceptance is established by this study.

The supported host mutation component passes **136/136 (100%)**, independently
reviewed with no exclusions or infrastructure kills. Eleven native UI tests are
authored and remain unrun. The full P0 phase gate still fails; P1–P8 have not started.

Four available developer tools have selected checksum-verified prototype pins in
`config/prototype-tools.lock.json`. A separately isolated Docker engine was
started, inspected and stopped without changing existing profiles. The minimum
OS/Watch coverage plan is concrete; actual native compatibility and required
interaction findings still block P0. Production bootstrap/CI belongs to P1.

The playbook assigns 91 baseline requirements and 18 improvements to 63 work packages across 11 phases. Its verification registry contains 133 QA scenarios, 25 security test cases and 38 security controls. These are prospective implementation and verification obligations. All native obligations remain unverified. The November 14 source refresh and product-roadmap documentation review are separate from implementation evidence.

The product promise is a free, private fasting and food app that makes an appropriate routine easy to follow, adjust, and return to. The [product roadmap](docs/product-roadmap.md) translates the project audit into twelve clearly specified items: seven upgrades to existing scope and five candidate extensions. The five candidates are recipes and batch portions; voice and nutrition-label capture; supported history import and local restore; meal planning and groceries; and appointment summaries. They have concrete acceptance criteria and promotion gates, but are not silently added to the mandatory launch barrier. Existing launch commitments remain intact.

The current requirement is an iPhone-first application matching Zero’s documented iOS capabilities. Read the [updated research and build scope](docs/zero-ios-research.md) and [dated source evidence](evidence/planning/2026-11-14-zero-research.json). The first phone build is a staged development milestone; full parity still requires every mandatory capability, including the later Watch companion.

## Start here

1. Read [AGENTS.md](AGENTS.md) for the instructions every implementation agent must follow.
2. Read the [implementation plan](docs/implementation-plan.md) for phases, dependencies, work packages, and completion gates.
3. Read [decisions](docs/decisions.md) for settled technology choices and named decisions that remain open.
4. Use the [agent workflow](docs/agent-workflow.md) to select, execute, review, and hand off a task.
5. Read the [product roadmap](docs/product-roadmap.md) for priorities, user journeys, acceptance criteria, dependencies, and the distinction between existing scope and proposed additions.

## Specifications

| Document | Purpose |
| --- | --- |
| [Product and design](docs/product-and-design.md) | Product scope, navigation, screens, interactions, accessibility, achievements, and personalization behavior. |
| [Product roadmap](docs/product-roadmap.md) | Twelve audit recommendations, seven existing-scope upgrades, five candidate extensions, acceptance criteria and promotion rules. |
| [Architecture](docs/architecture.md) | Technologies, module boundaries, dependency rules, app state, and platform integration. |
| [Data and synchronization](docs/data-and-sync.md) | Schemas, API contracts, local persistence, events, conflicts, provenance, resets, and deletion. |
| [Security and privacy](docs/security-and-privacy.md) | Threat model, controls, permissions, identity, AI processing, retention, and operational response. |
| [Quality and testing](docs/quality-and-testing.md) | Test scenarios, measurable quality targets, release gates, and required evidence. |
| [Sources](docs/sources.md) | Primary references and how they constrain the implementation. |
| [Backlog](docs/backlog.json) | Canonical work packages, requirement assignments, dependencies, ownership, and work-item states. |
| [Project status](docs/status.json) | Current focus, phase gate states, outstanding external dependencies, and implementation evidence. |

## Research and concepts

- [Zero feature evidence](output/zero-feature-parity.json) records 91 requirements with public sources and independent acceptance criteria.
- [Interface concepts](output/fasting-ios-concepts.html) contain illustrative HTML concepts. They are design references, not SwiftUI components or evidence that native features work.

The existing concept still displays the historical Today/Food/Achievements layout. It is retained as historical design evidence. P0-06 must produce and review the current native interaction prototype; documentation alignment does not complete that work.

The implementation closely follows Zero’s documented navigation: **Today, Explore, and Me**, with an optional **Meds** tab enabled in Settings. Food logging opens from Today and the global Add action; learning and challenge discovery live in Explore; history, charts, achievements and active/completed challenges live in Me. Exact current tab order and conditional-tab placement remain a P0-06/O013 verification item. This supersedes the earlier Today/Food/Progress/Guide hierarchy following the user’s explicit preference.

## Current technology baseline

The selected stack is Swift 6, SwiftUI, Swift Charts, protected local SwiftData, HealthKit, WidgetKit, App Intents, a SwiftUI watchOS companion, and an optional Supabase backend using Postgres and TypeScript Deno Edge Functions. XcodeGen generates Xcode projects around local Swift packages. Cloud AI runs behind a first-party gateway with explicit consent and validated responses.

The development environment was inspected on October 20, 2026: Xcode 27.1 build 27A9275, Apple Swift 6.4, and iPhoneOS SDK 27.1 are installed. Deployment targets are iOS 18 and watchOS 11; newer AI features require runtime availability checks. Exact external dependency and tool versions must be pinned in P0. On November 14, 2026, this workspace has only CommandLineTools selected and `xcodebuild` cannot run; the earlier observation does not establish current Xcode availability. P0-05 must restore/verify the full build environment. No dependency installation was performed for this documentation task.

## Validate the playbook

Run from the project root:

```sh
python3 scripts/validate_plan.py
python3 -m unittest discover -s scripts/tests -v
```

These commands check documentation, requirement and roadmap coverage, dependencies, state/evidence integrity, and the validator's rejection of invalid plans. They do not build or test an iOS application. Native and backend verification commands will be implemented in P1 and are specified in the quality plan.

The additional P0 tooling is runnable now:

```sh
python3 scripts/validate_contracts.py
python3 -m unittest discover -s Resources/Review -v
python3 scripts/doctor.py --output evidence/P0-05-toolchain/doctor.json
python3 scripts/mutation_test.py --plan config/mutation-plan.P0.json --output evidence/P0-05-toolchain/mutations.json
python3 scripts/phase_gate.py --phase P0 --plan config/mutation-plan.P0.json --mutations evidence/P0-05-toolchain/mutations.json
```

`doctor` and the phase barrier intentionally return failure while prerequisites
remain unavailable. The current mutation plan covers four new Python tools only
and declares incomplete phase scope. A future complete P0 mutation plan needs
reviewed coverage of all executable phase work, including earlier tooling. The
runner uses trusted test commands in temporary working copies; it is not an OS
sandbox, and its timeout does not promise termination of arbitrary child process
trees. Output is file-backed with a bounded retained tail; disk usage still depends
on the trusted command and timeout. No native/backend/clinical result is implied.

## Initial implementation sequence

Start with P0 evidence and contracts, then establish the shared foundation in P1. P2 data lifecycle and P3 reliable fasting precede the feature branches. Habits, food, insights, motivation, coaching, and Apple integrations can proceed in parallel only when their stated contracts and prerequisites are ready. Full public release requires all mandatory requirements and P10 gates; a prototype or partial beta does not establish full feature parity.

P3-06 and P3-07 now isolate local history correction and local device verification from P3-03/P3-05 cross-device integration. This permits earlier phone learning without declaring synchronization complete. The first priorities are dependable local tracking and recovery clarity, familiar-food convenience, and coordinated schedule adaptation. Candidate archive restoration and recipe features still need their documented promotion and contract gates before implementation.
