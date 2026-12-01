# iOS architecture and implementation contract

Status: proposed implementation specification; scope/contracts updated November 14, 2026. No application is implemented by this document. The feature baseline is [the 91-feature parity inventory](../output/zero-feature-parity.json); its evidence limitations remain applicable. This document owns module boundaries, runtime behavior, and platform integration contracts. [Data and sync](data-and-sync.md) owns record fields, command names, API routes, reconciliation, and deletion semantics. Changes to either contract require updating dependent phase tasks before implementation.

## 1. Product and platform decisions

- Build an original public iOS app. All planned features are free, including equivalents of the documented Zero Plus functions. There are no launch subscriptions, trials, purchase screens, premium flags, or paid entitlements. Household members use separate private accounts; free access does not imply shared health data.
- Ship native SwiftUI with Swift 6 language mode and strict concurrency. Deployment baseline is iOS 18; the companion baseline is watchOS 11. Newer SDK capabilities must be behind compile-time availability and runtime capability checks. Do not raise the whole app's minimum OS merely to enable an AI provider.
- Use `@Observable`, `@MainActor` screen models, constructor dependency injection, and asynchronous repository interfaces. Do not add a global mutable service locator or a large reactive/state framework.
- Use protected local SwiftData for durable application records, local files for media, and Keychain for credentials. Explicitly configure `ModelConfiguration.CloudKitDatabase.none`; Apple documents that this disables managed CloudKit sync. Personal health information must not be stored in iCloud under App Review §5.1.3. Exclude health databases, journals, photos, and sidecars from device/cloud backup paths as specified in the security document. [SwiftData configuration](https://developer.apple.com/documentation/swiftdata/modelconfiguration/cloudkitdatabase-swift.struct/none), [App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)
- Accounts are optional. Local tracking, manual food entry, confirmed local food records, history, programs, and compatible on-device inference work without an account. An account can enable independent choices for durable sync, transient cloud AI, social participation, and private-journal sync; these choices must not be bundled.
- Backend implementation is TypeScript/Deno Supabase Edge Functions, managed Postgres, SQL migrations, and pgTAP. Supabase Auth provides Apple, Google, and email/password access in the full baseline; Apple/email can be implemented first without removing Google from the completion gate. Domain traffic goes through the service gateway, with verified user JWTs and database-enforced authorization. Supabase is an infrastructure choice, not a compliance guarantee.
- Closely follow Zero’s documented navigation under D028: **Today**, **Explore**, **Me**, plus an optional **Meds** destination enabled through Settings. Today/global Add opens nested food logging; Explore owns learning/challenge discovery and nested coaching enhancements; Me owns profile, history/charts, achievements and active/completed challenges. Confirm current ordering/conditional placement in P0-06/O013. Medication mode remains local-only; a link cannot enable its tab or bypass consent.
- Charts use Swift Charts plus accessible tables/lists. Core calculations are deterministic domain functions, not chart-view calculations or LLM output.
- Original graphics, badges, educational content, and documented formulas are required. Public feature parity does not grant rights to Zero assets or access to its proprietary models.

## 2. Toolchain and dependency lock at P0

The parent agent observed Xcode 27.1 build 27A9275, Swift 6.4 (`swiftlang-6.4.0.34.1`), and iPhoneOS SDK 27.1 on this workstation. This is an environment observation, not proof that an equivalent CI image exists. iOS 27.0/27.1 simulators were observed; iOS 18 baseline execution still needs a supported device/simulator strategy.

Current recheck (November 14, 2026): the active developer directory is `/Library/Developer/CommandLineTools`, `xcodebuild -version` fails, and /Applications has no Xcode entry. Swift CLI 6.4 is present. The October Xcode observation above is historical and must be re-established before a native build.

P0 must record the exact chosen Xcode build, SDKs, Swift compiler, macOS runner, watchOS SDK, simulator runtimes, XcodeGen, SwiftLint, SwiftFormat, Deno, Supabase CLI, Docker engine, and PostgreSQL major version. XcodeGen, SwiftLint, SwiftFormat, and Deno were not in PATH when inspected; installation remains work. Commit resolved Swift packages, Deno dependency locks, tool checksums or reproducible installation references, and a compatibility matrix. Do not use unbounded `latest` references in the implementation or CI.

Use XcodeGen `project.yml` as the reviewed source for app/watch/extension targets and capabilities. Generate an Xcode project from it; do not create divergent manually configured entitlements in a generated project. Native SDK frameworks need no third-party package. Supabase Swift is the only preselected client package; add others only for a demonstrated gap, with license and privacy review.

## 3. Proposed repository layout

The [frontend](../frontend/README.md) and [backend](../backend/README.md) workspaces use the following production layout. P1 creates the first product targets. Root Contracts is shared and the synthetic study stays under Prototypes.

```text
frontend/
  project.yml
  Apps/
    iOS/FastingApp/                 composition root, lifecycle, routes, entitlements
    iOS/FastingWidgets/             WidgetKit families, controls, Live Activity views
    watchOS/FastingWatch/           companion navigation, command queue, snapshots
    watchOS/FastingComplications/   WidgetKit watch families
  Packages/
    ProductCore/
      Sources/DomainTypes/         IDs, quantities, clocks, day policies, provenance
      Sources/FastingDomain/       sessions, plans, overlap validation, commands
      Sources/NutritionDomain/     meals, portions, totals, targets, draft revisions
      Sources/MedicationDomain/    prescribed-course logs, symptom observations, reviewed estimate boundary
      Sources/HabitsDomain/        water, restoration, goal versions, daily progress
      Sources/ProgressDomain/      trends, comparisons, chart-ready values
      Sources/MotivationDomain/    awards, streaks, challenges, qualification rules
      Sources/GuidanceDomain/      reviewed policy, adaptation, content, coach tools
    ProductData/
      Sources/Persistence/         SwiftData models, mapper, store actor, migrations
      Sources/Sync/                outbox, transport DTOs, cursor, conflicts
      Sources/Account/             auth adapter, workspace lifecycle, consent state
      Sources/Media/               protected local files, upload lifecycle, downloads
    ProductPlatform/
      Sources/HealthIntegration/   HealthKit queries, import ledger, write jobs
      Sources/SurfaceIntegration/  widget snapshot, notifications, intent adapters
      Sources/WatchBridge/         WatchConnectivity protocol and receipts
      Sources/Intelligence/        Apple/model provider adapters, structured results
    ProductDesign/
      Sources/DesignSystem/        tokens, typography, components, motion, badges
    ProductFeatures/
      Sources/TodayFeature/
      Sources/FoodFeature/         nested Today/global Add flow, not a tab
      Sources/MeFeature/
      Sources/ExploreFeature/
      Sources/MedsFeature/          conditional medication root, reports, history and estimate detail
      Sources/AccountFeature/
      Sources/SharedLogging/
backend/
  supabase/config.toml
  supabase/migrations/           immutable ordered SQL migrations
  supabase/functions/service/    /v1 route handlers and provider gateway
  supabase/functions/_shared/    auth, DTO validation, errors, policy enforcement
  supabase/tests/                pgTAP and gateway contract fixtures
Contracts/                      OpenAPI, JSON Schema, versioned example payloads
Resources/                      original localized strings and reviewed content
docs/                           specifications, ADRs, review records
```

One package may export several narrowly scoped targets. Features depend on domain protocols and design components. Persistence and platform adapters depend inward on those protocols. The app composition root is the only layer that selects concrete adapters. Domain targets import Foundation only; they must not import SwiftUI, SwiftData, HealthKit, Supabase, WidgetKit, or an inference SDK. Do not pass `@Model`, `ModelContext`, `HKSample`, JWT strings, or provider response objects into domain or screen state.

## 4. Ownership of the 91 requirements

Feature IDs are stable acceptance references. The following is a routing index; the JSON inventory remains the detailed behavioral authority.

| Domain/feature owner | Requirement IDs |
|---|---|
| FastingDomain + TodayFeature | `fasting.start`, `fasting.timer_display`, `fasting.target_selection`, `fasting.target_change`, `fasting.end`, `fasting.summary`, `fasting.edit_active_start`, `fasting.backfill`, `fasting.edit_completed`, `fasting.saved_presets`, `fasting.compact_layout`, `fasting.share_summary` |
| GuidanceDomain + TodayFeature | `zones.education`, `zones.personalized_estimate`, `zones.progress_view`, `zones.activity_feedback` |
| NutritionDomain + FoodFeature | `food.photo`, `food.text`, `food.barcode`, `food.quick_picks`, `food.saved_meals`, `food.components`, `food.nutrients`, `food.manual_nutrient_edit`, `food.natural_language_correction`, `food.share_meal` |
| NutritionDomain + GuidanceDomain | `protein.personal_target`, `protein.daily_score`, `protein.real_time_update`, `protein.next_meal_guidance` |
| HabitsDomain + SharedLogging | `habits.select_pillars`, `habits.daily_goals`, `habits.timeline`, `habits.water_log`, `habits.water_goal`, `habits.mood_restoration` |
| ProgressDomain + MeFeature | `progress.calendar`, `progress.recent_fasts`, `progress.protein_water_charts`, `progress.biometric_trends`, `progress.weight_tools`, `progress.correlation_charts`, `progress.chart_customization` |
| MotivationDomain + MeFeature | `motivation.streaks`, `motivation.milestone_badges`, `motivation.achievement_gallery`, `motivation.achievement_integrity` |
| MotivationDomain + ExploreFeature (catalog/join) + MeFeature (attempt/history) | `challenge.timed`, `challenge.rolling`, `challenge.progress`, `challenge.multiple_leave`, `challenge.friends`, `challenge.completion_share` |
| SurfaceIntegration | `notifications.fasting_schedule`, `notifications.timer_milestones`, `notifications.nutrition`, `notifications.guidance`, `notifications.preferences` |
| GuidanceDomain + ExploreFeature + Media | `education.multimedia`, `education.search`, `education.bookmarks`, `education.feedback_downloads` |
| HealthIntegration | `integration.apple_health`, `integration.partner_sources`, `integration.resync_deduplicate`, `integration.manual_fallback` |
| SurfaceIntegration + WatchBridge | `ios.watch_timer`, `ios.watch_complications`, `ios.home_widgets`, `ios.lock_screen_widgets`, `ios.siri_shortcuts`, `ios.quick_logging_controls` |
| MedicationDomain + MedsFeature + ExploreFeature | `medication.mode`, `medication.dose_log`, `medication.reminders`, `medication.side_effects`, `medication.history_weight`, `medication.level_estimate`, `medication.education` |
| HabitsDomain + TodayFeature | `habits.daily_recap` |
| AccountFeature + Account + Sync | `account.authentication`, `account.profile`, `account.cloud_sync`, `account.export`, `account.reset_data`, `account.delete`, `account.household_access`, `account.language_preferences` |
| GuidanceDomain, enforced across all commands | `safety.eligibility`, `safety.stop_support`, `safety.independent_claims` |

Do not mark personalized stages, protein scoring, external partners, expert content, or social features complete because a placeholder screen exists. A missing reviewed method, partner permission, original content asset, or operational dependency remains an explicit requirement gap.

## 5. Domain interfaces and execution model

### 5.1 Shared value contracts

`RecordID`, `WorkspaceID`, `DeviceID`, `CommandID`, `RuleVersion`, and `AccountGeneration` are distinct wrappers around UUID/string values; they are not interchangeable strings. `Instant` is a millisecond-precision UTC instant. `Quantity` has a canonical decimal value and a dimension-checked unit. `DayKey`, `ReportingPolicy`, `SourceProvenance`, `Completeness`, and `RevisionToken` are defined in the data specification.

Domain values and DTOs are immutable `Sendable` structs/enums. Screen models hold snapshots and editable drafts rather than persistence instances. An injected `Clock` supplies `now`; `CalendarService`, `IDGenerator`, `CapabilityProvider`, `PolicyProvider`, and repository ports remove hidden dependencies on global time, locale, random IDs, or OS availability. Production IDs use UUIDv4; tests may inject stable IDs.

### 5.2 Required ports

| Port | Contract |
|---|---|
| `CommandDispatcher` | `execute(command)` asynchronously returns `LocalCommitReceipt` or typed `DomainError`; success means the local durable transaction completed, not that the server acknowledged it. |
| `FastingRepository` | Observe `FastingSnapshot`; query interval history; resolve session by stable ID. Mutation occurs only through commands. |
| `MedicationRepository` | Observe user-declared courses, dose facts, symptom observations and independently configured mode; writes use canonical commands. No dose selection or causal inference. |
| `MedicationLevelEstimator` | Return an O015-approved drug-specific estimate with model/input versions and uncertainty, or `unavailable(reason)`; never propose a dose or reuse the fasting-stage model. |
| `MealRepository` | Observe confirmed meals for an interval; load/save local draft; return template snapshots. Confirm/revise/delete through commands. |
| `HabitsRepository` | Observe selected pillars, goal versions, water/restoration records, and daily completeness. |
| `ProgressRepository` | Produce versioned, chart-ready points with units, gaps, source labels, and contributing record IDs; never infer missing as zero. |
| `MotivationRepository` | Observe awards, attempts, qualification facts, and optional social projection; no feature directly inserts an award row. |
| `AccountRepository` | Observe workspace/account lifecycle and consent receipts; authentication credentials stay behind its adapter. |
| `ContextRepository` | Observe the single `shared_context` aggregate and resolve a purpose-filtered `EffectiveContextSnapshot`, including context revision, effective key, next time boundary, and references to current profile/goals/eligibility. No feature maintains a second preference-memory model. |
| `SyncCoordinator` | Expose `SyncStatus`, request a bounded sync pass, retry selected conflict, and suspend for auth/consent/protected-data conditions. |
| `HealthDataProvider` | Return normalized imported deltas and source-aware aggregates; write only approved jobs. Expose availability separately from empty results. |
| `MealInferenceProvider` | Produce `MealEstimateProposal` for text/image/barcode context, with provenance, uncertainty flags, provider version, and cancellation; never persist a confirmed meal. |
| `CoachProvider` | Return a supported response and proposed tool actions. It can read only permitted tool summaries; every mutation requires the normal user-reviewed command path. |
| `PersonalizationEngine` | Pure evaluation of reviewed inputs/policy -> proposal + reasons + missing-input list + rule version. It cannot issue network calls or modify records. |
| `StageEstimator` | Return a versioned estimate with assumptions, limitations, and input IDs, or explicit `unavailable(reason)`. No invented production thresholds while validation is incomplete. |
| `NotificationPlanner` | Pure current state + preferences + time -> desired notification requests; platform adapter reconciles desired against scheduled identifiers. |
| `SurfacePublisher` | Publish a minimal atomic `SurfaceSnapshot` after a committed state change; no full database access from widgets. |

Repository observations use `AsyncSequence`-style immutable snapshots with cancellation. Each screen starts observation on activation and cancels on teardown. Query parameters include workspace, interval, and reporting-policy revision. Views do not poll the server or database every second.

### 5.3 One durable writer

`StoreCoordinator` owns the model container and one serialized write actor. A command is validated, then its aggregate changes, change receipt, local outbox row, and projection invalidations are committed in one local transaction. The UI observes only committed values. A failed save must leave no optimistic success, partial meal, half-ended fast, or queued command without its record change.

Use a process-local actor plus an explicit app-process execution boundary. A Swift actor alone does not serialize independent widget processes. Widgets read a small App Group snapshot. Mutating App Intents execute in the app process using supported runtime protocols; a protected-store failure returns an unlock/open-app path. Do not open the primary SwiftData store for ad hoc writes from widget extensions. Apple documents that `LiveActivityIntent` is performed in the app process and that intents are otherwise commonly performed in an extension. [Widget/App Intent execution](https://developer.apple.com/documentation/widgetkit/adding-interactivity-to-widgets-and-live-activities)

## 6. State machines and non-negotiable invariants

### 6.1 Fasting

Persistent states are `active`, `completed`, and `deleted`; `idle` is the absence of an active session. `goalReached` is a derived display state, not automatic completion. `conflicted` and `pendingSync` are synchronization overlays, not biological states.

| Input | Preconditions | Durable result |
|---|---|---|
| `fast.start` | Eligibility permits a fasting tool; no local active session; start <= now; interval has no confirmed overlap | New active session, target snapshot, idempotent command receipt |
| `fast.updateTarget` | Active session exists; reviewed target policy permits requested duration | Same start/ID; revised target and notification plan |
| `fast.editInterval` | Active: edit start only; completed: edit start/end; valid ordered times and no overlap | Same session ID; explicit correction history |
| `fast.end` | Session active, or same end already acknowledged | Completed at chosen valid time; end reason captured; no penalty for early stopping |
| `fast.backfill` | Completed past interval, end > start, no overlap | New completed session |
| `fast.delete` | Existing session and explicit user action | Tombstone and recalculation; accidental active session can be removed |

All surfaces dispatch these commands. Starting twice returns the existing active-session outcome and does not create a second local record. Concurrent remote starts are reconciled as specified in data-and-sync; an agent must not silently merge them. Intervals are half-open `[start,end)`, so a fast ending at 10:00 and another beginning at 10:00 do not overlap. The active interval extends to positive infinity for overlap checks. Reaching a target never extends the target or automatically starts the next fast.

An ongoing display computes `max(0, now-start)` from saved instants; remaining time is `max(0, start+target-now)`. Device clock changes may change displayed elapsed time; detect implausible clock movement and offer time correction rather than rewriting history. A monotonic clock may drive foreground animation, but is not persisted as cross-relaunch/cross-device truth. Do not run a background loop to keep a timer alive.

`End fast` remains reachable regardless of offline state, account expiration, missing imported metrics, or inference failure. Eligibility policy changes may disable starting or extending a plan; they must never disable ending the current fast.

### 6.2 Meal capture and correction

Draft states: `editing -> estimating -> reviewRequired -> confirmed`; error paths return `failedRetryable` or `editing`, retaining original inputs. A draft can also be `cancelled`. Inference proposals are immutable versions. A photo is optional; logging a name, serving, and available nutrient values manually is always possible.

Correction flow: create proposed revision against an exact meal revision -> present component and nutrient differences -> user accepts -> `meal.revise` atomically updates the aggregate and derived totals. If the meal changed while inference was running, show a stale-proposal comparison instead of overwriting it. Undo creates a new revision from the prior snapshot; it does not erase the audit trail or reuse a command ID.

Keep calculated component totals separate from explicit user total overrides. An override records its nutrient, nonnegative chosen total, reason/source, base component total and accepted revision. It never creates a negative fictional food component. Show both the component sum and effective total with a plain explanation of their difference. Daily totals use the effective value; a later component edit must explicitly reconfirm or clear affected overrides. Deletion/erasure overrides undo and audit retention: old payloads cannot remain accessible merely to preserve an undo path.

Cloud correction does not require that a meal exist in server health storage. In sync-off mode the provider receives only a bounded, explicitly consented transient meal snapshot, local revision and canonical input hash; the resulting proposal is checked against that exact still-current local revision before acceptance. It must not fetch or persist that local meal as an implicit sync action.

User acceptance confirms the entry, not the scientific accuracy of a model estimate. Provenance remains `aiEstimate`/`userEditedEstimate`; a reviewed photo never becomes a verified manufacturer label. Changing or deleting a meal recalculates totals once through projection invalidation. Relogging a template creates new IDs and timestamps and retains a template-version reference.

### 6.3 Personalization and safety

Eligibility states: `notAssessed`, `eligibleForReviewedTools`, `nonFastingTools`, `requiresProfessionalReview`; an assessment has a policy version, effective time, and optional local-only responses. Do not treat an LLM opinion as approval. Policies set allowed actions and conservative limits; exact clinical thresholds are release-blocking P0/P8 decisions requiring clinical review.

A weekly proposal transitions `proposed -> accepted | rejected | expired | superseded`. It cites observed behaviors, missing data, user constraints, and a reviewed rule version. Acceptance creates a plan revision with an explicit effective day. It cannot rewrite historical goals or increase fasting duration merely because the user completed a prior target.

`shared_context` is the sole owner of coaching tone, nutrition-detail preference, declared food/cuisine preferences, schedule preferences, and typed temporary constraints. It references goals, notification rules, body-profile inputs, and eligibility rather than duplicating their authority. An accepted context change creates a new `context_revision`; the effective key also changes at constraint time boundaries. Planner, reminders, food suggestions, coach and eligibility-filtered challenge/Watch projections consume the same effective key. Watch/extension delivery remains eventual and displays stale/pending state until it receives the new projection. Context values are user-inspectable and removable; purpose scoping cannot grant cloud processing or override eligibility.

Stage estimates and original protein summaries are separate from measured values and from the authoritative timer. An unavailable or unvalidated model produces no fabricated number. Their parity requirements remain open until a documented method and validation satisfy acceptance criteria. Do not claim identical Zero equations, measured fat oxidation/autophagy, diagnosis, or guaranteed weight loss.

### 6.4 Motivation and challenges

Awards are generated by a versioned qualification engine and have a unique `(workspace, ruleVersion, milestoneKey)` identity. Each stores contributing event IDs and an immutable earned fact. Corrections recalculate current progress; previously earned awards remain unless the user resets/deletes the relevant data. A retained award whose supporting record was removed is labeled as retained history and must not expose removed details.

An award's mutable `hidden_at` preference is separate from its immutable earned fact. `achievement.setHidden` hides or unhides it without changing qualification, streaks, challenges, earned date, or social visibility. Reset/account deletion removes the award and its visibility preference. A source-record delete removes private supporting payloads from all ledgers, including retained award details.

Keep `gapStreak` (the separately labeled documented gap-based fasting streak) and `weeklyConsistency` (planned participation/rest and safe-stopping measure) as distinct projections and rule versions under D019. Do not conflate their counts. The exact gap endpoint/comparison and eligibility fixtures must be frozen from the evidence in P0/P3; the product must never tell someone to continue fasting to protect either measure.

Challenge attempts transition `joined -> active -> completed | expired | left`. Membership is explicit. A repeated rolling challenge is a new attempt. Freeze the rule version and challenge time zone at join. Duplicate imported samples and command retries cannot qualify twice. Published definitions must explain backfilled-log eligibility; default is action occurrence within the attempt window and record creation after join, so retrospective bulk imports do not manufacture social progress. Planned rest and stopping for wellbeing are not punished.

### 6.5 Optional medication tools

These are independently specified product contracts for the refreshed baseline. Medication mode starts disabled. Explicit Me → Settings selection enables the optional Meds destination. The local-only preference, never a synced profile flag, controls tab availability; incoming data and links cannot enable it. Removing the selected Meds tab resolves unsaved work and returns to Today with focus preserved. Retained records stay reachable through the private Settings data route. Record only a user-declared current/past prescribed course, actual dose observations and optional symptoms. Course revisions preserve the schedule applicable when an event occurred. A current schedule change never rewrites previous doses. An absent entry is unknown, not nonadherence. No app/provider selects a dose, converts an unreviewed device unit into a mass, diagnoses a symptom, gives missed-dose/titration advice or infers medication efficacy from weight.

Reminders use a user-confirmed schedule plus reviewed time-zone/DST policy; missed events link to the declared instructions or care team without generating a new instruction. Mode off cancels reminders and hides cards while history remains; deletion is separate. Medication data is local by default. Optional cloud transmission requires `cloud_sync` plus separate `medication_sync`; it is excluded from AI prompts, social projections, widgets, Watch snapshots and Health write-back until a reviewed contract explicitly adds such a route. An estimate requires the O015 policy/model gate; synthetic fixtures and an unavailable screen do not satisfy live estimation parity.

## 7. Time, calendar, and units

- Persist absolute instants in UTC with millisecond precision and IANA event time-zone IDs. Store the local offset at capture as evidence; do not use an offset as a substitute for a time-zone ID.
- Persist duration in seconds; add seconds to an instant for a 14-hour fast. Never implement duration as `Calendar.date(byAdding: .hour...)` or a wall-clock-hour difference across DST.
- Reporting uses an explicit profile `reportingTimeZoneID`, initially the onboarding device zone. Travel does not silently regroup history. Date labels and number formatting use locale; business `DayKey` is Gregorian `YYYY-MM-DD` in the reporting zone, independent of the display calendar.
- A user can change reporting zone through a preview explaining that daily totals and charts will regroup. Rebuild daily projections and increment reporting-policy revision; preserve raw instants, goal-version effective date labels, earned awards, and frozen challenge windows. Never rewrite source records to make a chart look unchanged.
- Fast duration statistics assign a completed fast to its end day; an ongoing fast belongs in current-state views, not completed totals. A timeline displays real intervals across midnight. Do not count the same fast as two completed fasts because it spans two days.
- Recurring reminders use local wall time and a separate `followDevice` or `fixedZone` policy; defaults follow the device. DST nonexistent times move to the next valid instant; repeated times notify once at the first occurrence. Show the zone when it differs from reporting zone.
- Missing, zero, and unavailable are different. A measured zero may be valid for calories/water; an absent weight or unavailable permission must never become a zero chart point.
- Canonical quantity units and decimal serialization are defined in data-and-sync. Convert at input/output boundaries and round only for display. Never store strings such as `"170 lb"`, localized decimal punctuation, or a display-rounded value as the sole source of truth.

## 8. Platform adapters

### 8.1 HealthKit

Ask permission only when a selected feature needs a type. Permission to read is not observable as a simple granted/denied status; empty results can also mean no accessible data. HealthKit may be unreadable while locked. The adapter therefore exposes `available`, `unsupported`, `protectedDataUnavailable`, and `queryFailed`, plus samples/completeness, without pretending to detect denied reads. [Apple HealthKit privacy](https://developer.apple.com/documentation/healthkit/protecting-user-privacy)

Use observer + anchored queries for incremental import and deletion tracking, and appropriate statistics for source-aware daily sums. Store anchors only after their associated local transaction commits. Preserve raw source identity and derived-source semantics; Oura lowest overnight heart rate is not relabeled resting heart rate. No direct partner integration is considered delivered until access, terms, and scopes are confirmed. [HealthKit queries](https://developer.apple.com/documentation/healthkit/queries)

Write confirmed app-owned records only under a separate Health-write preference and per-type authorization. The import/write ledger prevents echo loops. A failed write remains a job with visible retry state; it must not roll back the local app log. Native fasting sessions and model-derived scores do not masquerade as unrelated HealthKit types.

### 8.2 Widgets, controls, Siri, and Live Activities

Publish `SurfaceSnapshot` after a successful local command and on a bounded refresh. By default it contains only an opaque generation/version, generic status, snapshot time, and privacy choice. Exact session ID/start/target/end/display preference/completion expiry are included only after an explicit exact-timer display choice. Timer timestamps are themselves sensitive. Omit weight, meal text, journals, eligibility, tokens, and AI data. When enabled, widgets derive a time label from dates; the OS can update dynamic-date text without continuously running the extension. [Dynamic widget dates](https://developer.apple.com/documentation/widgetkit/displaying-dynamic-dates)

Provide systemSmall/systemMedium Home widgets and appropriate accessory families, with status-specific deep links. A product decision sets completed-summary persistence to 15 minutes across app, Watch, and widgets; the historical 10/15-minute Zero-source conflict is not inherited. Widget refresh is system-controlled, so no promise of immediate screen refresh when suspended. Snapshot changes carry version/generation so stale summaries can be invalidated.

Start/end/check intents are idempotent and route to the same dispatcher. Mutating or sensitive intents require device authentication; Apple's default permits execution while locked, so this must be set deliberately. Quick food controls open an editable draft; they must not capture a photo or create a meal silently. Deep links are allowlisted navigation only and cannot delete/export records or run a mutation from URL parameters. [Intent authentication](https://developer.apple.com/documentation/appintents/appintent/authenticationpolicy), [Universal-link validation](https://developer.apple.com/documentation/xcode/supporting-universal-links-in-your-app)

A Live Activity is optional supplementary UI. Apple documents at most eight active hours and up to four additional Lock Screen hours, so do not promise uninterrupted Dynamic Island display throughout a 14/16-hour fast or automatically cycle activities to evade limits. End it on session end, logout, reset, or privacy withdrawal. [ActivityKit constraints](https://developer.apple.com/documentation/activitykit/displaying-live-data-with-live-activities)

### 8.3 Notifications

Use deterministic request IDs `reminder:<ruleID>:<occurrence>` and `fast:<sessionID>:<milestone>:<revision>`. Compute a bounded upcoming schedule, cancel obsolete IDs after edit/end/reset, and reconcile on foreground/time-zone changes. Local delivery works independently of a running app; alert presentation still depends on permission and system settings. [Local notifications](https://developer.apple.com/documentation/usernotifications/scheduling-a-notification-locally-from-your-app)

Start reminders can have multiple weekday/time rules. One-hour-left and goal-reached are independently configurable. If a reminder would be in quiet hours, skip it rather than queue a burst. A completed matching water/meal action suppresses its pending reminder. Never schedule a late one-hour-left alert after a shorter target change. Defaults, notification budget, quiet hours, and estimated-zone eligibility are reviewed policy values, not hard-coded throughout features.

### 8.4 Watch companion

The first companion version is paired-iPhone-authoritative, not an independent second server sync engine. Watch retains a minimal protected snapshot and a durable command queue. It can display provisional offline changes clearly; iPhone acknowledges accepted/rejected commands and publishes the canonical state. If locked-phone protection prevents a write, the command stays pending and the Watch shows that fact. It must never falsely report remote persistence.

Use WatchConnectivity `sendMessage` for immediate interaction when reachable, queued `transferUserInfo` for durable commands/receipts, and `updateApplicationContext` for replaceable latest snapshots. Delivery is opportunistic; no real-time guarantee. A command arriving by more than one mechanism retains one CommandID. Physical iPhone + Watch tests are required; Apple explicitly calls for physical devices for this transport. [WatchConnectivity](https://developer.apple.com/documentation/watchconnectivity/transferring-data-with-watch-connectivity)

### 8.5 Intelligence and content

Capability order: reviewed deterministic behavior/manual entry first; Apple on-device provider if available; optional ephemeral cloud provider after relevant consent and account authentication. A provider failure never disables core tracking. Apple currently offers on-device inference and newer image/PCC APIs; current PCC access additionally depends on entitlement, eligible Small Business enrollment/download count, quotas, region, and newer OS. Probe availability; do not assume all iOS 18 devices support those capabilities or that free unlimited cloud access is guaranteed. [Foundation Models](https://developer.apple.com/foundation-models-framework/), [PCC eligibility](https://developer.apple.com/private-cloud-compute/)

AI tools expose bounded, permission-filtered summaries rather than arbitrary database access. Model output is decoded into a schema, checked for units/ranges/unknown fields, and presented for review. Provider adapters implement deadlines, cancellation, cost ceilings, and fallbacks. Meals photos are transient by default; training/retention terms are a provider-selection gate. Prompts, raw images, and health text are excluded from operational logs.

Each remote processing disclosure is an immutable published policy version that identifies recipients/providers, allowed data categories, purpose and routing profile. Consent receipts and every job bind that exact version/hash. Gateway dispatch, retry, fallback, result access and callback handling must check the binding; a newly introduced provider or purpose requires a new disclosure/grant rather than reusing an old `cloud_ai=true` flag.

Every user-authenticated private read/write, including direct database RPC, must check live session identity as well as JWT validity, owner, account state, generation and purpose consent. The API and database transaction boundary use the same `session_id`/revocation check, so logout cannot leave a still-unexpired JWT capable of reading health data through an alternate path. Public catalog and the narrowly scoped content-free deletion-receipt endpoint are explicit exceptions; local offline actions require no remote session.

Erasure applies to health payloads in primary records, prior change envelopes, command results, derived caches, queued jobs and media. Retain only content-free replay/tombstone fences where needed. An offline account-deletion request clears the local account partition and stops transmission immediately after explicit confirmation, but remains visibly pending on the server until reauthentication and server acceptance; local clearing is never described as completed remote erasure.

The educational library uses immutable content versions, dated clinical review, licensed media references, and accessible transcripts. A manifest can be cached publicly; user bookmarks and feedback are private records. Downloads use a protected local cache with remove controls. Content withdrawal invalidates recommendation eligibility and downloaded access as appropriate; it does not silently erase the user's completion fact.

## 9. Errors, recovery, and observability

Public error categories are `validation`, `overlap`, `conflict`, `notEligible`, `protectedDataUnavailable`, `authorizationRequired`, `consentRequired`, `networkUnavailable`, `rateLimited`, `providerUnavailable`, `unsupportedCapability`, and `storageFailure`. Each has stable code, safe user copy, retryability, and optional field paths. Do not expose SQL, model prompts, provider errors, or JWTs to the user or telemetry.

Observe command duration, sync success/failure categories, queue age, migration outcome, redacted crash state, and model availability/cost counters. Do not attach health values, photos, food text, journal text, external subject IDs, or complete URLs containing tokens. Feature acceptance and clinical accuracy evaluations live in the dedicated test/quality plan; metrics do not substitute for those gates.

## 10. Phase handoff and unresolved gates

| Phase | Architecture deliverable / dependency |
|---|---|
| P0 evidence/contracts | Lock toolchain, 91-ID mapping, clinical owner, policy review process, storage/backup decisions, backend region/provider terms, schema/API fixtures. No placeholder threshold becomes a production default. |
| P1 project/design/backend foundation | Generate targets; compile package dependency graph; establish design tokens; create gateway, migrations, RLS harness, and fake repositories. |
| P2 data lifecycle/auth/sync | Implement record store/migrations, workspace isolation, consent/auth, command/outbox/sync, deletion/export, and conflict UI before features gain durable writes. |
| P3 fasting/plans | Implement state machine, interval invariants, timer surfaces, presets, reviewed plan persistence, and command contracts. |
| P4 habits/HealthKit | Normalize units, imports/provenance, selected pillars, goal versions, manual fallbacks; depends on P2 and P3 identity/time contracts. |
| P5 food/protein/AI | Draft/proposal/revision pipeline, templates, nutrient totals, reviewed target methods, provider gateway; can parallel P4 after shared contracts. |
| P6 history/insights | Build cacheable projections, charts, missing-data states, and source-aware comparisons on P3-P5 records. |
| P7 achievements/challenges | Version rules and facts, challenge windows, social opt-in, invite flow; requires lifecycle/deletion invariants before exposing other people's progress. |
| P8 adaptation/coach/content | Reviewed proposal engine, bounded coach tools, original content assets and validation; personalized-stage/scoring requirements need their own documented method. |
| P9 Apple ecosystem | Widgets/intents/Watch/Live Activities can proceed after P3 contracts; integrate P4-P8 summaries as those stabilize. |
| P10 release | Complete every accepted requirement or clearly change the release claim/scope; physical-device, security, clinical, accessibility, migration, and operational gates remain mandatory. |

Important unresolved decisions are exact clinical limits/formulas; validation of original stage estimates; external Fitbit/Oura access; food database geographical coverage; clinical/editorial asset production; production region and retention approval; OS/device AI capability matrix; and the affordable ongoing cloud/media budget. Until resolved, keep these requirements planned/blocked with a named owner, never silently replace them with fictional behavior.

## 11. Roadmap extension boundaries

The [product roadmap](product-roadmap.md) separates improvements to existing requirements from candidate workflows. R02 batch recipes, R03 voice/label capture, R04 supported import/archive restoration, R08 meal planning/groceries and R09 selected reports are candidate extensions, not additional implemented capabilities or mandatory launch requirements. The later-language part of R11 is also a candidate extension. Their contracts below constrain future design; they do not add a callable API, database migration, approved provider or clinical policy. Promote a candidate through the roadmap decision gate, assigned backlog requirements, reviewed canonical contracts, migration plan and QA/security mappings before implementation. Existing-feature upgrades still require their applicable contract and clinical gates, without a second scope-promotion step.

| Roadmap item | Domain and adapter ownership | Boundary |
| --- | --- | --- |
| R02 Batch recipes | NutritionDomain owns immutable recipe versions, ingredient provenance and deterministic portion arithmetic; Persistence owns storage; FoodFeature owns editing/review. | A consumed meal captures the selected recipe version and portion. Editing a recipe cannot rewrite prior meals. Raw/cooked state and known yield are explicit, never inferred unit conversions. |
| R03 Voice/label capture | NutritionDomain receives a bounded capture proposal; Intelligence owns capability-gated transcription/OCR adapters; Media owns temporary capture files; FoodFeature owns review. | Capture is user initiated and local first. Neither transcription nor OCR commits a meal. Unavailable local processing offers existing manual entry; remote processing requires the exact newly reviewed purpose/data path and never follows silently. |
| R04 Import/archive restoration | DomainTypes and each owning domain validate normalized candidates; Persistence owns protected staging and atomic activation; Account/Sync enforce workspace/generation/consent; AccountFeature owns preview and recovery. | File parsers are untrusted adapters, not command replayers. Restored data cannot restore identity, consent, eligibility, credentials, medication mode or remote authority. Existing record validation, tombstones and generation fences remain authoritative. |
| R08 Meal planning/groceries | NutritionDomain owns plan-item/recipe-version references and grocery quantities; FoodFeature presents them through the existing Today/global Add hierarchy. | Planned, purchased, prepared and consumed are different facts. Only a separately confirmed consumed meal enters intake totals, awards or Health write jobs. |
| R09 Selected report | ProgressDomain builds a deterministic report model from an authorized snapshot; an isolated platform renderer produces accessible output; MeFeature/AccountFeature own review/share. | No model or remote report service is needed. A report is a selected factual view, not a diagnosis, inferred adherence record or new health measurement. |

The candidate field and lifecycle contracts are canonical in [data and sync §14](data-and-sync.md#14-roadmap-data-contracts). Do not introduce parallel `Recipe`, `ImportRecord`, consent or context models in screens. Any newly selected platform framework, parser or document renderer needs pinned availability/dependency review under the existing architecture and security controls. Existing launch clients must reject unsupported input versions safely; adding these workflows must not alter their records or silently enable capture/sync.

R01 adaptive schedules, R05 elective non-fasting/maintenance, R06 completed weekly experiment reviews and R07 comeback behavior consume the same effective context, eligibility, goal and plan versions. A user-selected experience mode is a preference, not medical clearance. Expiring travel/recovery constraints must invalidate old suggestions and reminder projections across phone/Watch under the current delivery contract. A completed review relates to the accepted proposal and observed window, never retroactively changes its baseline, and never becomes evidence of treatment effectiveness.

R10 explanations and R12 data status are read models over existing authorities: source records and revisions, input coverage, estimate/rule versions, local commit receipts, pending outbox states, source-import results and export receipts. They cannot mark a queued write saved remotely, invent progress percentages or turn an estimate into a measurement. Display capture/source time, last attempt and last success separately. R11 cuisine benchmarks use declared evaluation categories; neither a locale nor a photographed meal authorizes an inference about ethnicity, religion or health. English remains the initial product language until a later translation/content/territory gate is accepted.
