# Product and Engineering Decisions

This register gives implementation agents a stable starting point. Accepted baseline decisions can be implemented within the user's authorized scope. Open decisions identify a named owner, the evidence needed, and the feature or release gate they affect. An open launch dependency does not prevent unrelated development with synthetic fixtures.

## Accepted baseline decisions

| ID | Decision | Reason and implementation consequence |
| --- | --- | --- |
| D001 | The public app is free initially. | All planned features are available without payment. Exclude billing, trials, subscriptions, advertising, and paywall infrastructure from launch. Revisit only if the user changes direction. |
| D002 | The full documented Zero Core and Plus baseline remains in scope. | Trace all 91 researched requirements to a work package. Separate functional equivalence from inaccessible proprietary formulas and catalogs. Improvements have separate requirement IDs. |
| D003 | iPhone is primary; support iOS 18 and later. The Watch companion targets watchOS 11 and later. | Validate the minimum versions on real devices or suitable runtimes before release. Newer APIs require compile-time and runtime availability guards. Android is out of scope. |
| D004 | Use native SwiftUI and Swift 6 with explicit concurrency isolation. | Use Observation and feature view models, constructor dependency injection, and small protocols. Avoid a heavy app architecture framework until a demonstrated need justifies an ADR. |
| D005 | Domain models and policies are plain Swift. | Foundation-only domain modules make behavior testable without UI, database, HealthKit, cloud, or a model provider. Platform adapters implement domain interfaces. |
| D006 | Use protected SwiftData for the local application store. | Local tracking works without connectivity. Keep persisted models separate from domain values and version migrations. No CloudKit synchronization of health data; exclude sensitive app files from iCloud backup. |
| D007 | Use optional Supabase infrastructure: Postgres, Auth, private Storage, and TypeScript Deno Edge Functions. | A first-party gateway validates identity, object access, consent, revisions, and limits. Postgres row-level security remains enforced beneath the gateway. Use separate development, staging, and production projects. |
| D008 | Optional cloud identity is separate from local guest use. | Local timer, manual food, habits, history, and local export require no account. Cloud AI, cloud synchronization, and private social features require a free account and applicable consent. Do not create anonymous server accounts in the first implementation. |
| D009 | Apple, Google, and email/password are planned account methods. | Implement provider-safe account linking, PKCE where applicable, and server token validation. Start with Apple and email while retaining Google in the full baseline; all three require verification before full parity. |
| D010 | Use a revisioned command and synchronization protocol. | Persist records and local outbox commands atomically; use stable client UUIDs, idempotency, server commit cursors, tombstones, and generation fences. Concurrent clinical or fasting state changes require explicit resolution. |
| D011 | The phone is the first Watch companion's mutation authority. | Watch commands can be queued provisionally offline and reconciled with the phone. The Watch cannot silently create a competing cloud source of truth. Confirmed and pending states must be visible. |
| D012 | Use timestamp-based fasting and explicit calendar policies. | UTC instants determine duration; preserved event time zones and explicit daily attribution determine calendars. Goal time is distinct from the actual end time. Target completion never automatically ends the fast. |
| D013 | Use a deterministic policy and achievement engine. | Version eligibility, plan, score, badge, and challenge rules. AI does not set safety eligibility, medication advice, or privileged permissions. Store enough provenance to explain a result. |
| D014 | AI uses a provider-independent boundary. | Prefer compatible on-device processing where validated. Evaluate Apple Foundation Models and optional PCC; use cloud providers only behind the gateway with consent, spending controls, and measured quality. No model provider is selected yet. |
| D015 | Food outputs are estimates until reviewed. | Store estimated versus confirmed states, portion assumptions, nutrition provenance, and corrections. Only confirmed appropriate records may be written to HealthKit. A photograph alone is not a measured nutrient analysis. |
| D016 | Superseded by D028: the earlier four-destination hierarchy. | Today/Food/Progress/Guide is historical. The user explicitly chose to follow Zero’s navigation on November 14; current routes follow D028 and product-and-design.md. |
| D017 | Create original branding, assets and content around the source-aligned interaction structure. | Closely follow the documented screen organization and navigation under D028. Earlier Quiet focus/Guided day concepts are exploratory references; neither overrides that structure or creates a second mandatory layout. Validate original styling and accessibility in P0-06. |
| D018 | Make privacy the default. | No health advertising, sale of health data, session replay, raw AI logs, or personal health payloads in analytics. Lock Screen details and social visibility are opt-in. |
| D019 | Keep original and improved consistency measures separate. | Support the documented less-than-24-hour fasting streak behavior and a clearly labeled schedule-based weekly consistency measure. Planned rest days follow the user's chosen plan. |
| D020 | Export and deletion are first-class features. | Provide account-free local machine-readable export and authenticated cloud export, clear local/remote deletion and reset states, and stale-device protections. Deleting app records cannot silently delete third-party HealthKit data. |
| D021 | Generate Xcode projects with XcodeGen around local Swift packages. | Maintain targets and settings in reviewed YAML. Pin the generator and dependencies; do not hand-edit generated project internals. Choose one project generation approach for all agents. |
| D022 | Pin the verified toolchain and dependencies. | Historical October 20 observation: Xcode 27.1 build 27A9275, Swift 6.4, iPhoneOS SDK 27.1. November 14 recheck has CommandLineTools selected and xcodebuild unavailable. P0-05 must establish full Xcode/CI availability and exact tool/package locks before feature work. Never select a floating `latest` image or unpinned build action. |
| D023 | Use measurable release evidence. | Each requirement links to acceptance criteria, tests, review, and evidence. A public launch requires all mandatory packages and P10 gates. Development builds and limited TestFlight studies can occur earlier with explicit remaining scope. |
| D024 | English is the initial language, with localized resources and accessible layouts. | Do not concatenate user-facing text or bake units into strings. Public product name and distribution territories remain open. |

The current architecture source is [architecture.md](architecture.md); record and endpoint details belong in [data-and-sync.md](data-and-sync.md). Security control details belong in [security-and-privacy.md](security-and-privacy.md). These decisions specify product choices; they do not certify compliance or provider eligibility.

## November 14, 2026 scope clarification

| ID | Accepted decision | Consequence |
| --- | --- | --- |
| D025 | Implement iPhone flows first, then the documented Apple companion surfaces. | Prioritize a verifiable native phone milestone. Keep Watch and all other mandatory baseline capabilities in the full-release gate; Android remains outside scope. |
| D026 | “Exactly like Zero” includes functional parity and closely following the documented screen/navigation structure. | The user explicitly selected navigation alignment after the source refresh. D028 replaces the prior four-tab assumption. Free/local access, original branding/assets and reviewed policies remain; inaccessible current interactions stay visible as evidence gaps. |
| D027 | Add the newly observed medication capability group and daily recap to the baseline. | The original 83 IDs remain stable; eight added IDs bring the baseline to 91. O015 gates live medication guidance/estimates. No medication dose decision is delegated to AI or an invented formula. |
| D028 | Accepted November 14: closely follow Zero’s navigation and screen organization. | Use Today, Explore and Me as base destinations with a Settings-enabled optional Meds destination; food remains a Today/global Add flow. Me owns history/charts/awards and active/completed challenges; Explore owns learning and challenge discovery/joining. Exact current left-to-right order, Meds insertion and unexposed routes require source/prototype evidence under P0-06/O013. Preserve route/draft state and local-only medication preferences. No record/schema migration is required because no app exists. |

The research refresh does not approve any clinical, privacy, legal or model policy. It records observable capabilities and independently specifies the contracts needed to implement them.

## November 14, 2026 product-audit decisions

The user requested clear file updates based on the project-wide feature audit. The following decisions govern those documentation changes. They do not authorize publication, production processing, purchases, or a claim that native functionality exists.

| ID | Status and decision | Problem, alternatives and implementation consequence |
| --- | --- | --- |
| D029 | Accepted for planning: use the twelve-item staged product roadmap. | Prioritize routines that fit real schedules, convenient familiar-food logging, constructive returns and understandable data. Seven items deepen existing requirements; five are candidate extensions with explicit promotion gates. Automatically making every suggestion a launch requirement would expand the existing release barrier without user evidence or estimates. Keep the 91 baseline and 18 improvement IDs stable, preserve all current mandatory commitments and the optional Live Activity, and track R01–R12 separately in backlog.json. |
| D030 | Accepted: separate local fasting correction and device proof from cross-device integration. | P3-03 previously coupled local editing to P2-03 synchronization. P3-06 owns local corrections after P3-02; P3-07 proves the local device behavior after local corrections/reminders. P3-03 integrates synchronization conflicts after P3-06/P2-03; P3-05 verifies the complete behavior after both local and integration evidence. Full release still depends on all four. A local milestone cannot mark a shared requirement or phase verified prematurely. |
| D031 | Accepted: clarify export scope and strengthen evidence checks. | SEC-026 requires consent history and derived values, while the export description was incomplete. The canonical contract now distinguishes exportable consent receipts, versioned derived snapshots and sensitive optional content from credentials/internal security records. Restoring an archive remains a separately gated candidate, not an implied capability of export. Both implemented and verified packages must have existing evidence and handoff files; independent substantive review remains necessary for verification. |

Affected requirements include `account.export`, `enh.local_guest`, `enh.adaptive_week`, `enh.shared_context`, `enh.tracking_modes`, `enh.comeback`, `enh.weekly_review`, `enh.estimate_uncertainty`, `enh.privacy_center`, `enh.budget_controls`, and the fasting editing IDs. [Product roadmap](product-roadmap.md) defines the complete mapping and acceptance extensions; [data and synchronization](data-and-sync.md) owns record semantics.

Migration and rollback: there is no native store or deployed API to migrate. These are planning schema/contract additions. A promoted candidate must have additive schema/API fixtures, migration and rollback tests, consent/data-purpose review and named implementation packages before code depends on it. Do not repurpose existing confirmed-meal, cloud-consent, eligibility or account-generation fields. Reverting a proposed feature specification cannot remove existing baseline requirements or historical review evidence.

Validation: P0-07 records plan-validator output, negative validator regression tests and independent documentation reviews. No clinical approval, food-model quality, import compatibility, real-device behavior or product-retention result is established by those checks. O002–O006, O010–O015 remain open where applicable. Exact tab order and Meds placement still require P0-06/O013 evidence.

## November 14, 2026 implementation execution

| ID | Status and decision | Consequence and validation |
| --- | --- | --- |
| D032 | Accepted engineering fixture profile `0.1.0` under the canonical v1 specification. | `Contracts/v1` specifies envelope, selected fast-end payload, result/error/consent shapes and synthetic success/conflict/retry/erasure fixtures. Result names use snake_case `command_id`, `aggregate_id`, `server_revision`, `commit_seq`, `snapshot` or the explicitly content-free `tombstone` profile. Independent review is recorded in `evidence/P0-03-threat-review/P0-02-independent-review.json`. This is a partial fixture profile, not a complete aggregate/API freeze or runtime authorization. Remaining payloads, endpoint schemas and Swift/TypeScript/SQL compatibility belong to the later foundation contracts before their consumers implement them. |
| D033 | Accepted current user instruction: execute through P8 in dependency order, test each phase and require a mutation kill rate strictly greater than 95% before advancing. | Exactly 95% fails; zero-mutant or incomplete runs fail. Timeouts, invalid mutants and infrastructure failures never count as killed. Preserve operator/source/test/input/plan hashes, baseline results and every survivor. Independent acceptance, actual native/device integration and qualified reviews remain mandatory. The current Python mutation plan is explicitly component-only and cannot pass a complete phase gate. |
| D034 | Accepted bounded P0 navigation-study dismissal receipt, version1. | P0-NAV04 explicitly tests dismissal after relaunch. Persist only `schemaVersion:1`, opaque UUID `generation` and Boolean `returnCardDismissed` in the prototype's private backup-excluded file. The Foundation actor has one owner per file, atomic replacement, revision/generation fencing and separate missing/corrupt/future/unavailable outcomes; presentation tokens reject stale completions. No health record, draft, plan, eligibility, account or domain outbox is stored here. This isolated UI-study schema does not replace P2's protected transactional records/outbox. Explicit reset replaces only this receipt; unsupported data is never automatically migrated. Actual iOS protection/process/UI behavior remains unverified; host checks and independent source review are retained under P0-06-study-choice-restoration. |

These decisions change no clinical rule, public scope, production persistence
schema or deployed API. There is no product store to migrate. D034 adds a separate
version1 synthetic UI receipt; removal discards only that study choice, while
future schema changes require explicit compatibility/recovery checks. D032 is additive preparation; version
any subsequent incompatible fixture change before provider/consumer adoption.
D033 changes verification obligations, with no authorized threshold reduction,
source exclusion to inflate a score, phase skip, production deployment or paid
service purchase. Reverting tooling cannot erase historical evidence. See the
[execution plan](phase-execution.md) for restart and phase boundaries.

## Open decisions and evidence

| ID | Owner | Required resolution | Latest gate affected |
| --- | --- | --- | --- |
| O001 | DESIGN and LEAD | Choose the public product name, trademark search process, brand, final visual direction, and original asset ownership. | P1 visual system; final name before P10 metadata. |
| O002 | CLINICAL | Review adult eligibility, exclusion situations, symptom handling, conservative permitted fasting targets, and re-screening rules. Publish signed versioned policy fixtures. | Before live fasting recommendations in P3. |
| O003 | CLINICAL | Approve hydration/protein target logic, units, special-case behavior, weight-goal boundaries, and the transparent daily score. | P4/P5 personalized targets. |
| O004 | CLINICAL and LEAD | Determine whether a personalized metabolic timing estimate can be responsibly supported. Specify evidence and uncertainty; do not fabricate Zero's formula. | P8 zone equivalents and full-parity release claim. |
| O005 | BACKEND and SECURITY | Select cloud region, operator entity, backup retention settings, vendor contracts, and allowed launch territories. Confirm health-data handling and required policy disclosures. | Before processing real beta data; P10 public availability. |
| O006 | IOS and BACKEND | Benchmark representative food photos and text across target cuisines; select on-device/cloud routes, provider terms, refusal/fallback behavior, and an owner-funded monthly operating budget. | Before real-user cloud AI in P5/P8. |
| O007 | IOS and BACKEND | Verify current Fitbit and Oura developer access, OAuth scopes, terms, rate limits, retention, and reviewer credentials. | P4/P9 partner integration completion. |
| O008 | LEAD | Obtain Apple Developer organization/team configuration, identifiers, entitlements, signing resources, and TestFlight ownership. | Device integration testing and P10 release. |
| O009 | CONTENT and CLINICAL | Approve original launch library inventory, authorship, reviewer names, licensing, accessibility transcripts, and review dates. | P8 library and P10 editorial gate. |
| O010 | DESIGN and QA | Validate the Zero-aligned navigation, screen hierarchy, original styling and achievement artwork against representative users and accessibility cases; record current tab-order evidence. | Before the native interaction contract is frozen. |
| O011 | IOS and QA | Obtain minimum-OS, small-screen, Apple Intelligence unsupported/supported, and Watch test devices or equivalent supported coverage. | P9 device verification and P10. |
| O012 | SECURITY and LEAD | Approve final retention matrix, privacy policy, consumer-health disclosures, processor terms, incident contacts, and external legal review for actual territories. | Before real-user external beta; P10. |
| O013 | LEAD and QA | Perform authorized hands-on Plus walkthrough for uncertain presets, badge/challenge catalog, onboarding, and conflicting public help. Update evidence without copying private assets. | P0 baseline freeze or explicit open coverage gate at P10. |
| O014 | IOS and BACKEND | Verify exact tool versions, Supabase SDK/CLI, Deno runtime, code generators, lint/format tools, CI image, and dependency licenses. Commit version locks and a clean bootstrap proof. | P0/P1 foundation. |
| O015 | CLINICAL, SECURITY and LEAD | Review medication-tracking audience, prescribed-schedule entry, units/catalog, symptom escalation, sensitive-data consent, regulatory disposition and any drug-specific level model/evidence. No dose selection, titration or missed-dose advice. | Before real-user medication flows in P4; before medication estimates/guidance in P8 and full parity claim in P10. |

## Changing a decision

Create an ADR entry with a stable ID, status, date, problem, options considered, chosen behavior, affected requirements, migration and rollback consequences, and validation. The lead resolves routine technical tradeoffs within the user's scope. Clinical, security, editorial, and legal gates require evidence from the designated reviewer; an agent must not impersonate that qualification.

Before changing a shared contract, notify its owners, list callers, update the canonical specification, and create compatibility tests. Keep implementation and documentation consistent in the same reviewed change. A later user instruction can supersede these choices; record the change and its downstream effects.
