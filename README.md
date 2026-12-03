# Fasting and Food App Implementation Playbook

This project plans a free public iPhone app with the documented capabilities of Zero Core and Zero Plus, original visual design, deeper personalization, and a substantial achievement system. It includes a planned Apple Watch companion. The product has no chosen public name yet.

The repository contains research, interface concepts, implementation specifications, a work backlog, executable P0 contract/verification tools and an isolated synthetic SwiftUI navigation study. No verified product app, deployed backend or production accounts exist. The 91 researched feature requirements describe publicly documented capabilities.

Local implementation through P10 follows component readiness, with separate code review and testing for each component. Phase acceptance stays sequential and requires a complete mutation kill rate strictly greater than 95%. P0 work includes synthetic contract fixtures, security and policy preparation, and executable verification tooling. P0 is open for remaining toolchain and native interaction evidence. [Execution plan](docs/phase-execution.md)

The [navigation study source](Prototypes/Navigation/README.md) includes typed routes,
draft/focus handling, local-only optional Meds controls and an explicitly provisional
layout chooser, fixed disrupted/return/non-fasting previews and explicit data
examples. Its Foundation model and minimal UI-dismissal receipt store pass 46 CLI
scenarios with 80,644 assertions. Only a version, opaque study generation and
dismissal flag are stored. The native prototype builds on Xcode 27.2 and runs
on the iOS 27.2 Simulator. Full study acceptance still needs the remaining
native, accessibility and participant findings.

The supported Swift host campaign has **136/136 assertion kills**. The
frozen native study baseline passed all **26 simulator tests**. Independent
Release tests then verified largest-text End on compact and large screens,
including system Light, Dark and separate Increase Contrast cases. P0 is
still open for the complete mutation campaign, remaining simulator variants
and the six-participant moderated study. The full-suite fallback classified
the uncovered receipt-path candidate as a survivor. P1 through P3 retain their bounded
components, including the app shell, protected local storage and standalone
fasting views. [Native baseline](evidence/P0-05-native-fresh-attempt/xcode-baseline-summary.json) · [Receipt fallback](docs/handoffs/P0-05-native-receipt-fallback.md) · [Display matrix](docs/handoffs/P0-06-simulator-display-matrix.md) · [Execution order](docs/phase-execution.md)

All 12 reference Mac toolchain probes passed. The isolated Docker engine,
locked PostgreSQL executable and synthetic Supabase Edge request passed
independent checks. The project’s hosted Apple qualification passed the exact
toolchain guard, Swift host checks and unsigned simulator build, with separate
code review and testing on the same evidence revision. Remaining bundled image
license triage is open. Production bootstrap and CI belong to P1.
[Reference Mac checks](docs/handoffs/P0-05-reference-mac-toolchain.md) · [Container results](docs/handoffs/P0-05-supabase-image-compatibility.md) · [License inventory](docs/handoffs/P0-05-supabase-image-license-inventory.md)
[Hosted Apple qualification](docs/handoffs/P0-05-hosted-apple-workflow.md)

The playbook assigns 91 baseline requirements and 18 improvements to 63 work packages across 11 phases. Its verification registry contains 133 QA scenarios, 25 security test cases and 38 security controls. Full product requirements are still pending. The November 14 source refresh and product-roadmap documentation review are separate from implementation evidence.

The product promise is a free, private fasting and food app that makes an appropriate routine easy to follow, adjust, and return to. The [product roadmap](docs/product-roadmap.md) translates the project audit into twelve clearly specified items: seven upgrades to existing scope and five candidate extensions. The five candidates are recipes and batch portions; voice and nutrition-label capture; supported history import and local restore; meal planning and groceries; and appointment summaries. They have concrete acceptance criteria and promotion gates, but are not silently added to the mandatory launch barrier. Existing launch commitments remain intact.

The [November 29 planning review](docs/handoffs/P0-product-plan-review-2026-11-29.md) prioritizes offline familiar-meal logging, an optional-weight maintenance path, understandable progress, and returning after a disrupted week. The [phase-by-phase product checkpoints](docs/implementation-plan.md#product-evidence-by-phase) and [task comparison protocol](docs/quality-and-testing.md#task-level-comparison-with-zero) define evidence for those workflows. P8 verifies phone behavior and the shared context contract. P9 owns Watch integration. Signed physical Watch checks run at P10-03.

The current requirement is an iPhone-first application matching Zero’s documented iOS capabilities. Read the [updated research and build scope](docs/zero-ios-research.md) and [dated source evidence](evidence/planning/2026-11-14-zero-research.json). The first phone build is a staged development milestone; full parity still requires every mandatory capability, including the later Watch companion.

## Start here

Production code is organized into [frontend](frontend/README.md) for the native
Apple apps and [backend](backend/README.md) for services and database ownership.
[Contracts](Contracts/README.md) is shared by both.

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
| [iOS implementation and security map](docs/implementation-map.md) | Phase-to-screen ownership, trust boundaries, verification and gaps. |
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

The approved provisional order is **Today → Explore → Me**, with optional **Meds** at the end when enabled. Food logging opens from Today and global Add. Explore owns learning and challenge discovery, and Me owns history, charts, achievements and active/completed challenges. Exact Zero ordering stays in the later parity review under D039.

## Current technology baseline

The selected stack is Swift 6, SwiftUI, Swift Charts, protected local SwiftData, HealthKit, WidgetKit, App Intents, a SwiftUI watchOS companion, and an optional Supabase backend using Postgres and TypeScript Deno Edge Functions. XcodeGen generates Xcode projects around local Swift packages. Cloud AI runs behind a first-party gateway with explicit consent and validated responses.

Deployment targets are iOS 18 and watchOS 11. Newer AI features require runtime availability checks. The reference host has full Xcode 27.2 (27B52), iOS/watchOS 27.2 SDKs and the iOS 27.2 simulator. Public CI environment evidence has its own qualification packet. P0-05 still needs applicable image license triage and a reviewed whole-phase mutation result. [Toolchain observation](evidence/P0-06-native-execution/toolchain.txt) · [CI environment](evidence/P0-05-public-apple-ci/README.md)

## Validate the playbook

Run from the project root:

```sh
make plan-check
python3 -m unittest discover -s scripts/tests -v
```

These commands check documentation, requirement and roadmap coverage, dependencies, state/evidence integrity, and the validator's rejection of invalid plans. They do not build or test an iOS application. Run `make foundation-check` for the available offline Swift, Python and Deno checks; its prerequisites and scope are documented in [foundation checks](scripts/README-foundation.md). ProductFeatures and rendered UI checks have separate component evidence. This does not pass a phase or release gate.

Run `make release-evidence` for the current phase, requirement and physical
check status and an audit of structured independent review and test pairs.
The report records historical receipts that need manual review and returns
an error for a conflicting structured pair. [Release sequence](docs/phase-execution.md)

Run the available P0 component checks from the project root. Send new output to a fresh scratch directory and preserve the archived reports.

```sh
python3 scripts/validate_contracts.py
python3 -m unittest discover -s Resources/Review -v
if p0_output=$(mktemp -d "${TMPDIR:-/tmp}/weight-loss-p0.XXXXXX"); then
  python3 scripts/doctor.py --config config/toolchain.P0-local.json --output "$p0_output/doctor.json"
  python3 scripts/mutation_test.py --plan config/mutation-plan.P0-python-prerequisites.json --output "$p0_output/python-prerequisites.json"
else
  printf '%s\n' 'Could not create a directory for P0 reports.' >&2
  false
fi
```

The reference doctor reports unresolved locks with a nonzero exit. The Python
prerequisite plan can establish only its component result. P0 requires a
complete, independently approved mixed report covering the assigned Python,
Swift host, native SwiftUI and browser sources. The mutation runner executes
trusted test commands in temporary working copies. The timeout applies to the
observed process. Output is file-backed with a bounded retained tail, and disk
usage depends on the command and timeout.
[Whole-phase qualification](docs/phase-execution.md#qualifying-the-whole-phase)

## Initial implementation sequence

Under D048, local development proceeds through P10 as component implementation prerequisites become ready. P2 data lifecycle and P3 reliable fasting precede the feature branches. Complete one component at a time with separate green code-review and testing verdicts on the same revision. Phase acceptance follows the [execution sequence](docs/phase-execution.md). The [P10-03 verification ledger](docs/deferred-device-verification.md) tracks all deferred physical-device checks. Full public release requires all mandatory requirements and P10 gates.

P3-06 and P3-07 isolate local history correction and local lifecycle verification from P3-03/P3-05 cross-device integration. The current execution sequence enters P3 after the P2 gate. The first priorities are dependable local tracking and recovery clarity, familiar-food convenience, and coordinated schedule adaptation. Candidate archive restoration and recipe features still need their documented promotion and contract gates before implementation.
