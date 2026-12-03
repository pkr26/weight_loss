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
| D028 | Accepted November 14: closely follow Zero’s navigation and screen organization. | Use Today, Explore and Me as base destinations with a Settings-enabled optional Meds destination. Food remains a Today/global Add flow. Me owns history, charts, awards and active or completed challenges. Explore owns learning and challenge discovery or joining. P0-06 verifies the provisional navigation and route behavior. D039 assigns exact competitor order and placement to later parity review under O013. Preserve route and draft state and local-only medication preferences. |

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

P0-07 records plan-validator output, negative validator regression tests and independent documentation reviews. O002–O006 and O010–O015 remain open where applicable. D039 assigns exact competitor tab order and Meds placement to the later O013 parity review.

## November 14, 2026 implementation execution

| ID | Status and decision | Consequence and validation |
| --- | --- | --- |
| D032 | Accepted engineering fixture profile `0.1.0` under the canonical v1 specification. | `Contracts/v1` specifies envelope, selected fast-end payload, result/error/consent shapes and synthetic success/conflict/retry/erasure fixtures. Result names use snake_case `command_id`, `aggregate_id`, `server_revision`, `commit_seq`, `snapshot` or the explicitly content-free `tombstone` profile. Independent review is recorded in `evidence/P0-03-threat-review/P0-02-independent-review.json`. This is a partial fixture profile, not a complete aggregate/API freeze or runtime authorization. Remaining payloads, endpoint schemas and Swift/TypeScript/SQL compatibility belong to the later foundation contracts before their consumers implement them. |
| D033 | Accepted November 14: test each phase and require a mutation kill rate strictly greater than 95% before advancing. D036 and D045 govern the current P0–P10 sequence. | Exactly 95%, zero-mutant runs and incomplete runs fail. Timeouts, invalid mutants and infrastructure failures never count as killed. Preserve operator, source, test, input and plan hashes, plus baseline results and every survivor. Independent acceptance, native integration and qualified reviews retain their phase requirements. D045 schedules physical-device execution at P10-03. |
| D034 | Accepted bounded P0 navigation-study dismissal receipt, version1. | P0-NAV04 explicitly tests dismissal after relaunch. Persist only `schemaVersion:1`, opaque UUID `generation` and Boolean `returnCardDismissed` in the prototype's private backup-excluded file. The Foundation actor has one owner per file, atomic replacement, revision and generation fencing, and separate missing, corrupt, future-version and unavailable outcomes. Presentation tokens reject stale completions. Only the isolated receipt is stored, with P2 owning protected transactional records and the outbox. Explicit reset replaces the receipt. Unsupported data requires an explicit compatibility or recovery decision. Later iOS Simulator tests cover the synthetic receipt save and relaunch. Physical protection tests remain pending at P10-03. [Receipt evidence](handoffs/P0-05-native-receipt-fallback.md) |

These decisions change no clinical rule, public scope, production persistence
schema or deployed API. There is no product store to migrate. D034 adds a separate
version1 synthetic UI receipt; removal discards only that study choice, while
future schema changes require explicit compatibility/recovery checks. D032 is additive preparation; version
any subsequent incompatible fixture change before provider/consumer adoption.
D033 changes verification obligations, with no authorized threshold reduction,
source exclusion to inflate a score, phase skip, production deployment or paid
service purchase. Reverting tooling cannot erase historical evidence. See the
[execution plan](phase-execution.md) for restart and phase boundaries.

## November 29, 2026 product and phase review

**D035 · Accepted planning clarification.** Evaluate whether the app is easier to live with through task-level evidence for offline logging, familiar-meal correction, understandable progress and returning after interruption. The phase checkpoints exercise an account-free non-fasting or maintenance path and optional weight display using the existing `enh.local_guest`, `enh.meal_memory`, `enh.tracking_modes`, `progress.weight_tools` and `enh.weekly_review` requirements. Compare usability on equivalent tasks and document each app's access tier.

The P8-06 dependency on P9-02 contradicted D033. P8-06 now verifies the phone and shared projection contract. P9-05 verifies that contract in simulation and integration. Under D045, signed physical Watch verification runs at P10-03. The planning validator rejects mandatory dependencies on later-phase packages. P0-05 owns whole-phase evidence qualification for Python, Swift and the browser map. P1-06 extends qualification to its applicable runtimes. A single complete phase rate strictly greater than 95% governs advancement.

This is a plan and validator change. Keep component reports archived with their original inputs and refresh affected reports for a future phase gate. See the [review handoff](handoffs/P0-product-plan-review-2026-11-29.md).

**D036 · Execution through P10.** The November 29 request extends D033's implementation sequence to the Apple ecosystem and release readiness phases. Each component needs implementation checks, a separate code reviewer and a separate tester before the next task starts. Phase mutation and evidence gates remain in force. Candidate discovery follows the roadmap promotion process, and external publication and deployment use the documented authorization process. [Execution sequence](phase-execution.md)

**D037 · Defer the physical iPhone VoiceOver walkthrough.** The November 29 request moves physical iPhone setup and the P0-NAV-13 VoiceOver walkthrough to P10-03. P0 still checks the applicable native focus, accessible labels, and simulator interactions. Leave P0-NAV-13 pending until the on-device walkthrough passes. D045 extends this deferral to all physical-device checks. Other evidence retains its original phase.

**D038 · Separate production workspaces.** Native Apple projects and Swift packages belong under `frontend/`. Supabase services and migrations belong under `backend/`. The clients and services consume a shared versioned contract in root `Contracts/`. Production implementation uses these boundaries as each phase passes. The synthetic navigation study remains isolated under `Prototypes/`.

**D039 · Approve the provisional app order.** Use Today, Explore, Me and optional last-position Meds in P1. Record exact Zero order and placement later under O013 before claiming that behavior matches. Validate our route behavior, conditional removal, draft recovery and accessibility under the existing criteria.

**D040 · Store mutation approval separately from phase status.** P0 status points to the approval record containing the independently reviewed plan and report digests. The report may fingerprint phase status as a validator input, so recording approval leaves that input unchanged. The mutation threshold, package checks and evidence requirements remain in force. [Approval record](../config/mutation-approval.P0.json)

**D041 · Superseded by D045.** Earlier guidance permitted implementation while earlier phase evidence was pending.

**D045 · November 30, 2026 user clarification: complete phases sequentially.**
This supersedes D041's allowance to start later-phase components while earlier
gates remain open. Complete each component in the earliest unfinished phase.
A separate independent code reviewer and a separate independent tester must
approve the same final revision before the next component begins. Advance after
all nonphysical acceptance, integration, security and test criteria pass and the
complete phase mutation kill rate exceeds 95%. Transfer every physical-device
check to the [P10-03 verification ledger](deferred-device-verification.md) with
its original criteria and pending status. Existing P1–P3 work and bounded
evidence stay available for their scheduled phases. Release readiness requires
the actual device results. There is no data migration.

**D046 · December 3, 2026 user direction: begin P1 development while P0 evidence is open.**
Use the planned six-adult cohort as a planning assumption and proceed with
bounded local P1 development using synthetic fixtures. Record actual consent,
accessibility input, task outcomes and independent review when the moderated
study takes place. P0 acceptance and Q-UX-01/Q-UX-02 remain pending until the
study evidence is available. The exception allows P1 implementation under
accepted contracts. Phase acceptance still follows D045 in sequence, each
component still requires separate review and testing on the same revision, and
the complete mutation threshold remains strictly greater than 95%. Keep the P0
package dependencies, remaining simulator and license work, and public release
requirements. This decision changes scheduling and requires no data migration.

**D048 · December 3, 2026 user direction: continue local development through P10.**
Pick components in phase order as their implementation dependencies become
ready. Local development can proceed while an earlier phase awaits acceptance
evidence. This extends the D046 P1 exception through P10. Keep building one
component at a time with implementation checks, separate code review and
independent testing on the same revision. Record which dependencies are ready
and keep pending acceptance work in its owning phase.

Formal acceptance retains the D045 sequence and the complete mutation rate
strictly greater than 95%. Record the actual participant, simulator,
integration, security and qualified review evidence. Continue to defer physical
checks to P10-03. Implementation still depends on applicable contracts, inputs
and earlier behavior. This scheduling change requires no data migration.

**D047 · December 3, 2026: use a development Food draft link.** The iPhone
shell accepts `dev.local.fastingapp://open/food-draft` for local navigation.
The exact URL has no inputs. It uses the same draft as Today and Add,
preserves the initiating tab and stack, and waits for guest welcome to
finish on first launch. An existing Food editor keeps its state. This
development route needs no server association, authentication change or
data migration. Public link association and additional destinations require
their own review and tests.

**D042 · Proposed November 29, 2026: version the timestamp contract clarification.** The earlier `0.1.0` timestamp schema could accept RFC 3339 leap seconds in conforming schema validators, while the existing Python fixture validator rejected them. The Swift domain implementation also rejects them. Profile `0.2.0` narrows the proposed wire subset to Gregorian years 0001–9999 and seconds 00–59, with UTC `Z` and exactly three fractional digits. The alternative of accepting leap seconds would require a distinct representation and cross-runtime semantics that the current POSIX-style timestamp does not provide. This affects timestamp fields in the proposed shared fixtures and future consumers; every consumer must validate date-time format and real calendar dates as well as the schema pattern, because the pattern alone is insufficient. There is no deployed API or product data to migrate. Existing valid fixtures remain unchanged; reverting to `0.1.0` would restore the earlier broader schema and require a compatibility review before any consumer adoption. D032 and its historical review remain intact. The narrowed profile and its cross-runtime tests require independent review and testing before they are verified.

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
| O010 | DESIGN and QA | Validate the Zero-aligned navigation, screen hierarchy, original styling and achievement artwork against representative users and accessibility cases; record current tab-order evidence. | P0 acceptance requires moderated tasks and simulator accessibility. D046 permits P1 development while this evidence is open. D039 defers exact competitor ordering to parity review. D045 moves physical checks to P10-03. |
| O011 | IOS and QA | Obtain minimum-OS, small-screen, Apple Intelligence unsupported/supported, and Watch test devices or equivalent supported coverage. | Simulator and availability evidence in the owning phases. Physical verification at P10-03. |
| O012 | SECURITY and LEAD | Approve final retention matrix, privacy policy, consumer-health disclosures, processor terms, incident contacts, and external legal review for actual territories. | Before real-user external beta; P10. |
| O013 | LEAD and QA | Perform authorized hands-on Plus walkthrough for uncertain presets, badge/challenge catalog, onboarding, and conflicting public help. Update evidence without copying private assets. | P0 baseline freeze or explicit open coverage gate at P10. |
| O014 | IOS and BACKEND | Verify exact tool versions, Supabase SDK/CLI, Deno runtime, code generators, lint/format tools, CI image, and dependency licenses. Commit version locks and a clean bootstrap proof. | P0/P1 foundation. |
| O015 | CLINICAL, SECURITY and LEAD | Review medication-tracking audience, prescribed-schedule entry, units/catalog, symptom escalation, sensitive-data consent, regulatory disposition and any drug-specific level model/evidence. No dose selection, titration or missed-dose advice. | Before real-user medication flows in P4; before medication estimates/guidance in P8 and full parity claim in P10. |

## Changing a decision

Create an ADR entry with a stable ID, status, date, problem, options considered, chosen behavior, affected requirements, migration and rollback consequences, and validation. The lead resolves routine technical tradeoffs within the user's scope. Clinical, security, editorial, and legal gates require evidence from the designated reviewer; an agent must not impersonate that qualification.

Before changing a shared contract, notify its owners, list callers, update the canonical specification, and create compatibility tests. Keep implementation and documentation consistent in the same reviewed change. A later user instruction can supersede these choices; record the change and its downstream effects.

**D043 · Proposed November 29, 2026: reject ambiguous raw JSON members.** The earlier proposed fixture profile did not specify duplicate JSON object names. Swift and Python parsers have been observed to select different duplicate values. Proposed profile `0.3.0` requires unique decoded object member names at every nesting depth and rejects non-JSON numeric constants and fractional or exponent numeric tokens that overflow binary64 to a non-finite value before schema validation. Plain integer tokens are limited to 1,024 decimal digits, excluding a leading minus; endpoint schemas impose their own field-specific bounds. Unpaired UTF-16 surrogate escapes are invalid in all strings and keys. Escaped-equivalent names are duplicates. JSON Schema cannot express this after parsing. The offline fixture harness enforces the rule; the Swift decoder must enforce it before this component is verified, and a future gateway must independently enforce it before authorization and validation. No gateway or deployed API exists in this workspace, and existing valid fixtures remain unchanged. This narrowing requires independent review, cross-runtime tests and refreshed mutation evidence; reverting it would restore ambiguous raw-wire behavior and requires compatibility review.

**D044 · Proposed November 30, 2026: permit stopping without a reason.** The 0.3.0 proposed `fast.end` fixture profile required `end_reason`, while the local fasting-session domain allows an explicit safe stop without a reason. Profile `0.4.0` keeps `end_at` required and accepts an absent `end_reason`; if present, it must be one of the existing enum strings, and explicit null is invalid. No reason is invented, and stopping locally must not be blocked for lack of one. Existing valid fixtures remain unchanged and the command's `schema_version` remains 1. Older strict readers can reject new payloads without a reason, so any future deployment must coordinate acceptance and capability rollout before sending them. The Swift `FastEndPayload.endReason` property becomes optional: existing initializer calls with a reason remain valid, but source readers that assumed a nonoptional value must adapt. This profile has no deployed API, migration or existing real records; no authorization, sync, clinical or phase-gate claim follows. Independent cross-runtime review and testing are required.
