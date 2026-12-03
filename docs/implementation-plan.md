# Phased Implementation Plan

The release target is a free public iPhone app with the documented Zero Core and Plus feature groups, original design and content, stronger personalization, and an Apple Watch companion. The work is divided into eleven phases with explicit contracts and exit evidence. Implement one component at a time. D048 permits local development through P10 in phase order as component prerequisites are ready.

P0 has executable contract fixtures, prerequisite verification tools, independently reviewed preparation artifacts and an isolated SwiftUI navigation prototype. The native study has bounded Simulator test evidence. The implementation spans P0 through P10, with independent review and testing after every component and a complete mutation kill rate strictly greater than 95% for sequential phase acceptance. [Execution sequence](phase-execution.md)

## Scope and completion

The [research baseline](../output/zero-feature-parity.json) contains 91 requirements with public evidence and independent acceptance criteria. [backlog.json](backlog.json) maps every baseline ID and each additional requirement to work packages, owners, specifications, and verification expectations. [status.json](status.json) records phase gates and external dependencies; work-package states live only in the backlog.

The baseline includes fasting, food and nutrition, protein, hydration, six habit pillars, journaling, measurements, charts, educational content, achievements, private challenges, notifications, Apple surfaces, partner integrations, accounts, export, reset, and deletion. Billing and subscription-sharing mechanics do not belong in a free app. Each household member can use a separate free account; data is not shared between family members automatically.

Feature parity means an independently built, tested equivalent of the observable capability. It does not mean reproducing a private metabolic equation, copying a content library, or asserting health outcomes. Unresolved evidence, clinical, provider, and territory decisions remain visible in the [decision register](decisions.md).

### iPhone-first delivery order

1. P0 research/contracts/toolchain, then a running source-aligned phone shell with base and optional-Meds navigation.
2. Durable local fasting and plans, then manual habits/food/history with failure recovery.
3. Complete phone parity, including current medication tracking, reviewed content/estimates, food inference, privacy/account flows and motivation. The 18 improvements remain visibly separate; they can follow baseline flows during development.
4. Integrate and independently verify widgets, controls, Watch and approved partners once phone commands are stable.
5. Use P10 for the full required baseline and mandatory improvements. An early phone demo/beta is explicitly incomplete and makes no full-parity claim.

This ordering changes implementation priority, not mandatory release scope or the clinical/privacy gates. Read the [research refresh](zero-ios-research.md) for the observed-current versus independently specified behavior mapping.

### Product-audit roadmap and delivery boundaries

The [product roadmap](product-roadmap.md) specifies twelve audit recommendations with user examples, owners, dependencies and R01–R12 acceptance criteria. Seven deepen existing implementation requirements; five specify candidate extensions. The backlog stores their classification and mappings separately from the 109 implementation requirements. A candidate is not a required launch feature, an available UI route, or completed work merely because its design is written down.

| Track | Concrete work | Existing package or promotion boundary |
| --- | --- | --- |
| Reliable local foundation | Current native navigation, protected records, accessible End fast, history corrections and honest local-save status; export follows the existing lifecycle milestone | P0-02/P0-05/P0-06, P1, P2-01, P3-01/P3-02/P3-04/P3-06/P3-07. P2-04 still owns account-free local export and retains its account/sync lifecycle implementation dependencies; the local fasting split does not accelerate that package. Archive restoration is candidate R04, not part of existing export by implication. |
| Daily convenience | Fast familiar-meal reuse/correction, regional food benchmarks, simple journal/detail choices and transparent provenance | Existing P5 and R05/R10/R11. Batch recipes R02 and voice/label capture R03 require promotion before their implementation packages are added. |
| Real-life adaptation | Explicit schedule circumstances, one coherent preference model, return-after-break choices and completed weekly reviews | R01/R06/R07 through P3/P7/P8. Existing clinical and shared-context gates apply. |
| Validated expansion | Supported history migration/restore, meal planning/groceries, appointment summaries and later language/territory expansion | Candidate R04/R08/R09 and later portion of R11; promote only after concrete user evidence, contracts, estimates, reviewer responsibilities and QA ownership are recorded. |

Promotion means a dated decision records the feature boundary, whether it is launch-mandatory or a later enhancement, new requirement IDs, package dependencies, canonical schemas/consent, test ownership and an achievable evidence plan. Update both forward and reverse coverage links and release gates when required. Until then, candidate acceptance scenarios remain discovery criteria rather than passed release tests. Existing free access, original branding, Today/Explore/Me plus optional Meds, and all mandatory baseline commitments remain unchanged.

### Product evidence by phase

Judge the weight-management experience on a full week of normal use, including disruptions and maintenance. The [comparison protocol](quality-and-testing.md#task-level-comparison-with-zero) defines how to measure the daily tasks where we aim to outperform Zero. Work packages remain the source of implementation dependencies and verification.

| Phase | User outcome and evidence to collect |
| --- | --- |
| P0 | Review the original native flows for start, early stop, a missed day and choosing a routine without fasting or weigh-ins. Record the comparative tasks and public source limits while P0-05 resolves native tooling and whole-phase mutation coverage. |
| P1 | In the phone shell, start as a guest and find the first relevant action from Today. Exercise text sizing, accessibility labels and focus, supported simulator assistive input, and the optional Meds route with synthetic data. Track the physical VoiceOver walkthrough at P10-03. |
| P2 | Prove that a committed local record survives interruption and that its status is understandable without sign-in. Verify account-free export and lifecycle behavior in their existing packages. |
| P3 | Demonstrate the fastest safe path to start, stop early and correct a fast. Verify relaunch, offline use and reminder cancellation in the simulator and integration suite. Record physical checks for P10-03. |
| P4 | Demonstrate optional weight and habit entry, a clean hidden-weight experience and clear source labels. Review Meds separately under its qualified gates. |
| P5 | Prove that a guest can find, adjust and save a familiar meal in airplane mode and after relaunch. Measure the effort and correctness of repeat logging and preserve the manual route through provider failure. |
| P6 | Demonstrate how a sparse or corrected weight history changes the chart and the explanation. Complete a week of local food, habit and optional weight tracking without a fast, account or provider call. |
| P7 | Verify that a return after a missed week offers a relevant next step and preserves prior progress. Check applicable rewards with fasting and weight hidden. |
| P8 | Close the weekly loop with a review and one optional, editable next step. Verify the phone and shared contract. P9-05 owns Watch integration coverage. Run the signed physical Watch checks at P10-03. |
| P9 | Verify shared-context propagation, truthful pending and stale states, privacy and authorized controls in paired simulation and integration. Preserve signed paired hardware checks at P10-03. |
| P10 | Reconcile usability, operational and release evidence against the full scope. Publish only build-specific claims supported by the evidence and use unresolved findings to prioritize fixes. |

### Internal study and private beta admission

| Build | Evidence and admission boundary |
| --- | --- |
| P0/P1 interaction study | DESIGN and QA use synthetic histories on supported devices under the existing study protocol. A navigation result supports only the tested interactions. |
| Private local tracking build | QA and IOS confirm the relevant real-device cases, protected persistence, offline recovery, accessible End fast where enabled, and a clear list of enabled flows. LEAD resolves O008 for distribution and O005/O012 as applicable to the study and its data. CLINICAL approves the health features exposed to participants. Local studies may collect routine-fit feedback under the approved research protocol. |
| Private build with connected features | Enable each connected capability only after its own lifecycle/security and operational checks, vendor and territory decisions, current disclosures and applicable purpose consent. O006 gates live AI and O007 gates approved partners. Verify the manual/offline fallback and rehearse disabling the remote path before exposing it. |

LEAD records the build, audience, admitted features, approvals and stop/rollback owners before each study. QA, SECURITY and CLINICAL can pause affected testing for the existing severity and safety findings. P10 governs public release.

## Technology choices

| Area | Selected technology | Implementation rule |
| --- | --- | --- |
| App | Swift 6, SwiftUI, Observation, Swift concurrency | Feature view models and constructor injection; domain logic remains independent of UI and platform SDKs. |
| Charts | Swift Charts and accessible data summaries | Preserve units, data provenance, missing values, uncertainty, and a text/data alternative. |
| Local records | SwiftData, protected app files, separate persistence adapter | Atomic local changes and outbox; versioned migrations; no CloudKit health synchronization. |
| Health | HealthKit | Just-in-time permission requests, source identifiers, incremental imports/deletions, and confirmed write-back only. |
| Apple surfaces | WidgetKit, App Intents, UserNotifications, conditional ActivityKit | Shared minimal projection and idempotent commands; no promise of one uninterrupted long-fast Live Activity. |
| Watch | SwiftUI watchOS app and WatchConnectivity | Phone authority, queued provisional commands, explicit reconciliation, and complications. |
| Backend | Supabase Postgres, Auth, private Storage, TypeScript Deno Edge Functions | First-party gateway plus database row-level security; separate environments and migrations. |
| Identity | Supabase Swift SDK, Sign in with Apple, Google, email/password | Optional free accounts; provider-safe linking; secure token lifecycle. |
| Food data | USDA FoodData Central plus independently approved supplemental sources | Cache public data, retain food/version/portion provenance, and verify license and cuisine coverage. |
| AI | Provider-independent domain interfaces; conditional Apple Foundation Models; approved cloud gateway | Explicit processing consent, structured validated outputs, evaluation fixtures, and deterministic fallbacks. |
| Build | XcodeGen, Swift Package Manager, pinned lint/format tools | Generated projects, committed resolution files, exact tool locks, reproducible CI. |
| Verification | Swift Testing, XCTest/XCUITest, Deno tests, pgTAP, device checks | Test domain invariants, database authorization, integration failures, and native accessibility. |
| Automation | GitHub Actions when a repository exists | Least-privilege tokens, pinned actions, isolated signing jobs, protected release environment. |

Exact module and endpoint contracts belong in [architecture.md](architecture.md) and [data-and-sync.md](data-and-sync.md). Do not create alternative copies of those contracts in feature modules.

## Roles and ownership

| Role | Responsibility |
| --- | --- |
| LEAD | Scope, integration order, contract decisions, task assignment, and evidence review. |
| IOS | Native features, local persistence adapters, Apple integrations, and device behavior. |
| BACKEND | Identity integration, API gateway, Postgres migrations, synchronization, storage, and provider adapters. |
| DESIGN | Product flows, design tokens, assets, motion, native interaction review, and accessibility design. |
| QA | Independent scenario verification, test data, evidence, performance, and release coverage. |
| SECURITY | Threat model, authorization review, retention verification, secrets, and incident readiness. |
| CLINICAL | Qualified review of eligibility, targets, symptom handling, claims, and educational health content. |
| CONTENT | Original educational inventory, production, transcripts, localization readiness, and editorial maintenance. |

One agent can hold several engineering roles, but an agent cannot claim a clinical or legal qualification it does not have. Reviews of high-impact changes should be independent of their implementation owner.

## Dependency map

```mermaid
flowchart TD
    P0[P0 Evidence and contracts] --> P1[P1 Shared foundation]
    P1 --> P2[P2 Data lifecycle and synchronization]
    P2 --> P3[P3 Reliable fasting and plans]
    P3 --> P4[P4 Habits and HealthKit]
    P3 --> P5[P5 Food and protein]
    P4 --> P6[P6 History and insights]
    P5 --> P6
    P3 --> P7[P7 Achievements and challenges]
    P4 --> P7
    P5 --> P7
    P6 --> P8[P8 Personalization and guidance]
    P7 --> P8
    P3 --> P9[P9 Apple ecosystem]
    P4 --> P9
    P5 --> P9
    P8 --> P9
    P6 --> P10[P10 Public release]
    P7 --> P10
    P8 --> P10
    P9 --> P10
```

Content planning, clinical review, partner-access investigation, and device procurement begin in P0 and continue alongside engineering. The graph shows integration dependencies. The execution order governs advancement through P10, and work-package dependencies in the backlog govern eligibility within that order. [Execution sequence](phase-execution.md)

## Phase P0 Evidence and Contracts

**Outcome:** agents have a confirmed scope, stable boundaries, source freshness notes, owners, and a reproducible toolchain proposal before implementing features.

**Entry:** this playbook and the research baseline exist.

| Work package | Owner | Concrete work |
| --- | --- | --- |
| P0-01 | LEAD and QA | Review all 91 source requirements; map inputs, outputs, screens, edge cases, and uncertainties. Perform an authorized hands-on Plus walkthrough where access exists. Keep unavailable checks visible. |
| P0-02 | IOS and BACKEND | Review module boundaries, record schemas, commands, endpoint envelopes, error codes, time semantics, and test fixtures. Record accepted contract versions. |
| P0-03 | SECURITY | Review the threat model, data flows, consent purposes, cloud region proposal, vendor requirements, and release security gates. |
| P0-04 | CLINICAL and CONTENT | Open the clinical decisions, prepare candidate policies and an original content inventory, identify reviewers, and define the evidence needed for approval. |
| P0-05 | IOS and BACKEND | Verify Xcode/SDK/CI compatibility, pin dependencies and audit licenses. Qualify the whole-phase mutation gate with complete Python, Swift and browser inventories, fresh evidence and independent verdicts. |
| P0-06 | DESIGN and QA | Test ordinary-day, disrupted-day, and return-after-break prototypes; choose the native interaction baseline and accessibility priorities. |
| P0-07 | LEAD with DESIGN, IOS and QA | Incorporate the product audit, twelve-item staged roadmap, canonical contract clarifications, local-task split, evidence validation and independent documentation reviews. Documentation-only completion does not pass the whole P0 gate. |

**Exit evidence:** every requirement is assigned; contract review comments are resolved or explicitly bounded; unknowns have owners and latest decision gates; pinned toolchain choices are recorded; prototype review findings are captured. Unresolved clinical approval can remain open, but live recommendation work cannot pass its later gate without it.

## Phase P1 Shared Foundation

**Outcome:** a running native shell and local backend test environment support feature work safely.

**Entry:** use the reviewed P0 contracts and pinned toolchain. D048 permits
local P1 development before P0 acceptance. P1 verification requires
P0 acceptance and all P1 checks.

| Work package | Owner | Concrete work |
| --- | --- | --- |
| P1-01 | IOS | Generate iPhone, Watch, widget/control extension, unit-test, and UI-test targets. Add modular packages, configurations, dependency locks, and simulator bootstrap. |
| P1-02 | IOS and BACKEND | Implement shared identifiers, clocks, unit types, result/error types, repository interfaces, command envelopes, and synthetic fixtures. |
| P1-03 | DESIGN and IOS | Implement tokens, typography, reusable controls, navigation, sheets, states, accessibility labels, reduced motion, and native preview fixtures. |
| P1-04 | BACKEND and SECURITY | Bootstrap local Supabase, initial schema and RLS, authenticated gateway skeleton, configuration validation, and migration tests. |
| P1-05 | IOS and SECURITY | Implement onboarding, purpose-consent interfaces, guest-mode routing, safe feature availability, profile/preferences, and privacy settings against synthetic repository fixtures; durable behavior follows in P2. |
| P1-06 | QA and LEAD | Add build/test entrypoints and CI checks. On a fresh checkout, qualify the applicable Swift, Deno and database mutation evidence for the languages introduced by P1, with synthetic data and no production secrets. |

Before a P2 client or gateway consumes a new record type or endpoint, P1-02/P1-04 version its wire and error shapes and specify shared success, rejection and replay fixtures for Swift, Deno and persistence. The P0 fixture profile covers a subset of those shapes. Validate runtime authorization and storage invariants separately from schema parsing.

**Exit evidence:** clean native build and package tests; the Today/Explore/Me shell and conditional Meds destination work in light/dark and large text, including state restoration and removing a selected optional tab; local RLS denial tests pass; secrets are absent; unsupported services have explicit states; bootstrap works on a second clean environment. The shell is not a finished feature release.

## Phase P2 Data Lifecycle and Synchronization

**Outcome:** records survive app termination and safe edits; optional accounts can synchronize without cross-user leakage or stale-data resurrection.

| Work package | Owner | Concrete work |
| --- | --- | --- |
| P2-01 | IOS | Implement protected versioned SwiftData models, local repositories, atomic commands/outbox, migrations, and recovery from interrupted writes. |
| P2-02 | IOS and BACKEND | Implement Apple and email/password authentication, Google access, PKCE/provider linking, refresh/logout behavior, and safe guest-to-account migration. |
| P2-03 | BACKEND and IOS | Implement command submission, revision preconditions, idempotency, per-account commit cursors, pull pagination, retry/backoff, and conflict presentation. |
| P2-04 | IOS and BACKEND | Implement local/cloud export, consent withdrawal, account reset, account deletion, retention jobs, generation fences, and disconnected-device handling. |
| P2-05 | SECURITY and QA | Verify cross-account isolation, expired/revoked identity, private object access, stale commands, reset/deletion races, and restore behavior. |

**Entry:** P1 domain and backend interfaces exist. Use synthetic local/staging accounts until territory/vendor/privacy gates allow real-user data.

**Exit evidence:** migrations preserve fixtures; commands are idempotent; retries never duplicate records; concurrent changes are resolved or surfaced; export reconstructs user-owned records; reset/deletion cannot be undone by an offline device; two-user negative authorization tests pass.

## Phase P3 Reliable Fasting and Plans

**Outcome:** the main fasting experience is dependable, editable, and usable offline.

| Work package | Owner | Concrete work |
| --- | --- | --- |
| P3-01 | IOS and CLINICAL | Implement reviewed eligibility states, permitted target configuration, manual target selection, weekly plans, planned breaks, and re-screening triggers. |
| P3-02 | IOS | Implement start/change/end, full/compact display, elapsed/remaining modes, preset management, session summaries, and calendar attribution. |
| P3-06 | IOS | Implement local active/completed timestamp corrections, backfill, deletion/undo and overlap validation with protected storage and atomic outbox behavior; no remote synchronization completion claim. |
| P3-07 | QA | Verify local timer/correction/reminder behavior using the simulator and deterministic integration tests. Carry the supported-phone termination, relaunch, offline retries, DST/travel, storage failure and accessible early-stop checks to P10-03. |
| P3-03 | IOS | Integrate local corrections with P2-03 revisioned synchronization, competing device changes, tombstones and explicit conflict recovery. |
| P3-04 | IOS | Implement weekday start reminders, target notifications, quiet hours, notification budget, rescheduling, and deep links. |
| P3-05 | QA | Test process termination, reboot/relaunch, DST, travel, clock changes, multiple devices, offline retries, and early ending. |

**Entry:** P2 local command and lifecycle contracts pass. Live automatic targets require the clinical policy gate; manually exercising synthetic policy fixtures does not constitute clinical approval.

P3-06 depends on P3-02 and P2-01. P3-07 depends on P3-06 and P3-04. Under D048 the local suite can run when its implementation dependencies are ready. P3 acceptance requires P2 acceptance, including P2-03. The local backend test harness remains part of P1-06. P3-03 depends on P3-06 and P2-03. P3-05 requires P3-03, P3-04 and P3-07 and owns the complete timer/planning integration check. Use the same local commands and domain models in both tracks.

P3-07 can contribute local evidence to existing QA cases. A case covering additional cross-device behavior stays `not_run` until its full scenario passes. Requirements shared with P3-03/P3-05 remain unverified, and P3 stays open, even after the local milestone passes.

**Exit evidence:** one canonical active fast; no overlapping accepted history; reaching a goal never auto-ends a fast; edits update all projections and reminders; all invariant and failure tests pass; users can always reach End fast.

## Phase P4 Habits and HealthKit

**Outcome:** daily habits and measurements have reliable units, provenance, permission behavior, and history.

| Work package | Owner | Concrete work |
| --- | --- | --- |
| P4-01 | IOS | Implement selectable pillars, hydration increments/exact totals/history edits, mood/journal, restoration, and reviewed daily goals. |
| P4-02 | IOS | Implement weight and other supported manual measurements, goals, timeline, date/time editing, source labels, and unit conversion. |
| P4-03 | IOS and SECURITY | Implement HealthKit authorization, supported type mapping, anchored imports/deletions, source deduplication, confirmed write-back, and revocation handling. |
| P4-04 | BACKEND and IOS | Implement approved Fitbit and Oura OAuth adapters, scope display, import/provenance rules, rate limits, resync, and disconnect. |
| P4-06 | IOS and CLINICAL | Add optional medication mode, declared prescribed courses, dose/symptom records, reminder lifecycle and medication/weight history under O015. |
| P4-07 | QA and SECURITY | Verify medication units, gaps, cancellation, privacy/consent, exports and deletion; no dose advice or inferred adherence. |
| P4-05 | QA | Verify no-data/denied/locked-device behavior, duplicate sources, midnight-spanning sleep/workouts, units, retrospective corrections, and journal privacy. |

**Entry:** P3 record/event interfaces are stable. Partner approval directly gates P4-04 and its dependents. D048 allows independent local components as their implementation dependencies become ready. P5 acceptance requires P4 acceptance.

**Exit evidence:** quantities round-trip correctly; imported and local data remain distinguishable; reconnection does not double-count; deletions are reconciled; confirmed exports do not create import loops; no sensitive data appears in logs.

## Phase P5 Food and Protein

**Outcome:** all documented logging methods work, corrections propagate, and estimates remain transparent.

| Work package | Owner | Concrete work |
| --- | --- | --- |
| P5-01 | IOS and BACKEND | Implement meal/component/portion schemas, manual nutrition editing, data-source adapters, food cache, and unit handling. |
| P5-02 | IOS | Implement text/photo/barcode entry, review and confirmation, saved meals, Quick Picks, favorite portions, corrections, and sharing. |
| P5-03 | BACKEND and SECURITY | Implement ephemeral private upload, media validation, AI consent enforcement, provider routing, structured output validation, timeout/retry/cancel, and spend controls. |
| P5-04 | IOS and CLINICAL | Implement reviewed protein targets and a transparent daily summary/score; recalculate after accepted edits and offer reviewed meal guidance. |
| P5-05 | QA and CLINICAL | Benchmark representative cuisines, mixed dishes, package portions, oils/sauces, adversarial images/text, refusals, and unavailable-model fallbacks. |

**Entry:** D048 permits local food components as their implementation dependencies become ready. P5 acceptance requires P4 acceptance. Durable food records use P2 contracts. Live AI requires provider/privacy clearance and explicit consent. Live personalized targets require clinical review.

**Exit evidence:** all entry methods have success, correction, cancellation, and unavailable states; accepted meal edits update totals/charts/awards exactly once; unconfirmed estimates are not written as confirmed HealthKit nutrition; validated performance/quality thresholds and costs are documented.

## Phase P6 History and Insights

**Outcome:** the app explains the user's records accurately over the full retained history.

| Work package | Owner | Concrete work |
| --- | --- | --- |
| P6-01 | IOS | Build calendar, recent-fast ledger, daily timeline, multi-range graphs, goal overlays, and full-history navigation. |
| P6-02 | IOS | Add biometric trends, graph ordering/show-hide, fasting overlays, source/sample-count display, and missing-data behavior. |
| P6-03 | IOS and CLINICAL | Implement reviewed insight templates and sufficiently supported associations; display uncertainty and avoid causal or biological measurement claims. |
| P6-04 | QA and DESIGN | Reconcile every chart against fixture records, verify accessibility/scrubbing, date ranges, units, empty states, and large-history performance. |

**Entry:** fasting, habit, and meal event/record contracts are stable. Build layout fixtures early; verify completed flows only against real adapters.

**Exit evidence:** charts and exports reconcile; zero is distinct from missing; corrections invalidate derived data; calendars follow the canonical time policy; all retained ranges remain accessible without payment.

## Phase P7 Achievements and Challenges

**Outcome:** meaningful, explainable rewards and private cooperative challenges work with reliable history.

| Work package | Owner | Concrete work |
| --- | --- | --- |
| P7-01 | IOS and DESIGN | Implement versioned achievement definitions, award ledger, progress projection, gallery/details, earned dates, hiding, and optional celebrations. |
| P7-02 | IOS | Implement the documented fasting streak separately from schedule-based weekly consistency, comeback milestones, and deterministic recalculation after edits. |
| P7-03 | BACKEND and IOS | Implement timed/rolling challenge definitions, joining/leaving/rejoining, qualifying-action rules, progress, and completion history. |
| P7-04 | BACKEND and SECURITY | Implement private friend invitations, membership authorization, chosen progress visibility, expiry/revocation, and native share previews. |
| P7-05 | QA and DESIGN | Verify deduplication, offline reconciliation, retroactive entries, rule changes, invite abuse, reduced motion, and illustration accessibility. |

**Entry:** event contracts from P3/P4/P5 are stable. Artwork and rule fixtures can be prepared earlier. Social features require free identity and explicit visibility choices.

**Exit evidence:** an award has an explainable trigger and version; retries cannot duplicate it; challenge progress respects membership/start/end/eligibility; rest days follow chosen plans; private progress cannot leak through links or search.

## Phase P8 Personalization and Guidance

**Outcome:** remembered preferences change the planner, reminders, coach, and content consistently, with user control.

| Work package | Owner | Concrete work |
| --- | --- | --- |
| P8-01 | IOS | Implement editable preference memory, temporary circumstances, effective dates, consent scoping, and propagation to all relevant features. |
| P8-02 | IOS and CLINICAL | Implement reviewed weekly review, one proposed experiment, adaptive schedule options, accept/edit/decline, and explanation/provenance. |
| P8-03 | IOS and BACKEND | Implement coaching tone, bounded conversation, approved knowledge retrieval, structured proposals, safety escalation, and on-device/cloud unavailable modes. |
| P8-04 | CONTENT and IOS | Produce and integrate original reviewed articles/audio/video, search/type filters, bookmarks, ratings, transcripts, downloads, and review metadata. |
| P8-05 | CLINICAL and IOS | Implement the approved educational zone equivalent, uncertainty display, and any separately validated personalized estimate/activity feedback. |
| P8-07 | CLINICAL and IOS | Implement original reviewed medication education and any separately validated medication-level estimate; safe unavailable state until O015 passes. |
| P8-06 | QA and CLINICAL | Evaluate context consistency across phone recommendations, reminders and challenge eligibility, plus clinical boundaries, untrusted input, sparse data, correction memory, tone and unsupported health claims. Verify the shared projection contract for later Watch consumption. |

**Entry:** adequate record/insight interfaces exist. Content production begins in P0. The live metabolic-estimate feature stays gated until O004 resolves, and medication estimates/guidance require O015; full parity cannot be claimed by hiding an unresolved mandatory capability.

**Exit evidence:** user-approved changes propagate everywhere; the coach cannot override eligibility/security; remembered context is inspectable/removable; cloud processing obeys consent; educational media is original, accessible, reviewed, and updateable.

## Phase P9 Apple Ecosystem

**Outcome:** iPhone extensions and Watch use the same domain behavior and remain honest about pending/offline states.

| Work package | Owner | Concrete work |
| --- | --- | --- |
| P9-01 | IOS | Implement Home/Lock Screen widgets and time-since-last-fast projections, privacy preferences, stale states, and timeline refresh behavior. |
| P9-02 | IOS | Implement Watch timer controls, goal/start edits, accidental-fast deletion, complications, queued offline commands, and reconciliation. |
| P9-03 | IOS | Implement Siri/App Intents, app-icon meal shortcut, and supported Lock Screen/Control Center/Action button controls. |
| P9-04 | IOS | Evaluate conditional short-phase Live Activities with lifecycle limits, cancellation, privacy, and dependable fallback. |
| P9-05 | QA and SECURITY | Exercise paired/unpaired/locked/offline/reinstalled states, duplicate commands, stale widgets, consent withdrawal, pending Watch commands, availability guards and shared context in the applicable simulators and integration suites. Track the signed hardware cases for P10-03. |

**Entry:** timer contracts are stable for widget/Watch work; meal controls require P5 routes. Live Activities are an enhancement, not a substitute for the main app/widget and not evidence of a complete long-fast timer.

**Exit evidence:** all commands are idempotent and reconcile with phone authority; extensions cannot bypass eligibility or leak sensitive state; nonphysical surface checks pass, including availability guards and supported minimum-OS simulator cases where available. Physical checks, including minimum-OS coverage that requires hardware, remain pending at P10-03 under D045.

## Phase P10 Public Release

**Outcome:** a complete, reviewed, operable App Store release with traceable evidence.

| Work package | Owner | Concrete work |
| --- | --- | --- |
| P10-01 | LEAD and QA | Audit the complete baseline and enhancements; reconcile every requirement to implementation, test, and independent review. Resolve source conflicts or record a user-authorized scope change. |
| P10-02 | SECURITY | Run the security release suite, verify vendor settings/retention/deletion, least-privilege access, backup restore drills, incident contacts, and threat-model changes. |
| P10-03 | QA and IOS | Run the device matrix, accessibility, performance, long-history, migration, offline, sync, and crash/recovery suites. Execute all deferred physical-device checks in the [verification ledger](deferred-device-verification.md), including P0-NAV-13. |
| P10-04 | LEAD, CLINICAL, and CONTENT | Complete beta learning, claim/content review, privacy/consumer-health disclosures, support material, metadata, age rating, and review notes/demo access. |
| P10-05 | BACKEND and LEAD | Establish capacity/cost alerts, feature kill switches, operational dashboards without health payloads, migration rollout/rollback, support and staged release. Rehearse degrading or rolling back cloud features while preserving safe local stop/export and data-erasure fences. |

**Entry:** all mandatory feature phases are integrated. Distribution and production changes require the authorization appropriate to the actual action; local implementation and validation continue without repeated approval requests.

**Exit evidence:** no unresolved release-blocking security findings; required clinical/editorial/privacy gates have real reviewer evidence; requirements reconcile; production-like recovery/deletion works; real-device quality targets pass; support and incident owners exist. App Store acceptance is an external result, not a claim made by an agent after upload.

## Common task completion rules

Each package needs a task brief with affected requirement IDs, owned paths, input/output contracts, exclusions, tests, and review owner. Split packages into tasks small enough for one clear handoff. A task must not absorb unrelated cleanup, speculative features, or contract rewrites.

Use these backlog states:

| State | Meaning |
| --- | --- |
| planned | Work is specified but its prerequisites or task brief are not ready. |
| ready | Prerequisite work is verified, contract references are current, and ownership can be claimed. |
| in_progress | One named owner has claimed the paths and is implementing the accepted scope. |
| blocked | A specific prerequisite or external dependency prevents the remaining acceptance criteria; independent work may continue. |
| implemented | Code and implementation tests exist; required independent verification remains. |
| verified | Required acceptance evidence is complete, with independent code review and testing green on the same final revision. |

The phase gate stays open until all mandatory packages pass the evidence due in that phase. D045 moves every physical-device check to P10-03 and leaves the associated full-case verification pending until the check passes. A release blocker cannot be converted into a hidden feature flag and then counted as completed parity.

The P10 task dependencies include every mandatory prior-phase package, so a dependency-based task picker cannot bypass early verification suites. Optional Live Activity work is not a prerequisite for mandatory release work. Full QA/security scenarios have explicit coverage and final-review ownership in the backlog; earlier phases run the portions relevant to their actual implemented capability and leave later cross-feature outcomes pending.

## Component sequence and critical ownership

Assign one implementation owner, a separate reviewer and a separate tester to each component. Limit implementation to one component in the active phase. Shared schemas, migrations, synchronization, routing, privacy and rule versions each have one integration owner.

Agree on contracts and synthetic fixtures before implementing dependent client and server components in order. Each mock-backed screen needs integration with actual persistence and services before its end-to-end feature can pass. Merge dependent changes in order and rerun the relevant contract tests.

## Estimation and delivery checkpoints

Use P0 to estimate the backlog against an actual team and device/vendor/reviewer availability. A planning range for this full scope is roughly six to nine months with two experienced engineers plus part-time design, QA, clinical, content, and security support. It is a provisional range, not a delivery commitment or an agent speed guarantee.

Review progress at these checkpoints:

1. **Foundation checkpoint:** clean project, accepted contracts, local secure data, identity/sync tests.
2. **Tracking checkpoint:** reliable fasting, habits, food, and history on a device.
3. **Experience checkpoint:** original UI, achievements, private challenges, coaching, and learning integrated.
4. **Ecosystem checkpoint:** Watch, widgets, controls, and third-party sources verified.
5. **Release checkpoint:** all requirement, security, privacy, clinical, editorial, and operational gates complete.

Use a limited internal or external TestFlight study to answer a defined question at an appropriate checkpoint. Label unfinished scope; do not treat participation or retention observations as proof of clinical effectiveness.

### Free-service operating envelope

Before real-user cloud AI, O006/P5-03/P5-05 must supply an owner-funded model for 100, 1,000 and 10,000 monthly active users as planning scenarios, not forecasts. Record request frequency, retries, model mix, local-processing availability, provider prices/date, storage, egress and support assumptions; show sensitivity and budget headroom. Define server-side request/concurrency limits, truthful quota/reset copy, draft retention and manual/offline recovery. Free access cannot become a trial or payment gate. P10-05 verifies alerts, capacity, provider failures and operating ownership. See the operating-envelope acceptance case and artifact requirements in quality-and-testing.md.

### Early feasibility and research deliverables

P0-04 must document feasibility and evidence needs for O004 metabolic estimates and O015 medication-related estimates early. A safe unavailable screen protects users while work is incomplete; it does not establish parity for an unresolved mandatory feature. Only a recorded scope decision can change that obligation.

P0-06 must verify the approved provisional route hierarchy, including conditional Meds. D039 puts exact Zero ordering confirmation in later parity review. DESIGN and QA prepare the multiweek research protocol alongside short usability tests. Actual participant work follows appropriate real-data and privacy gates. The protocol includes return after interruption and low-tracking or non-fasting experiences, and reports incomplete participation and limitations.
