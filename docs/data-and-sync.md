# Data model, command protocol, and synchronization contract

Status: proposed v1 implementation specification; additive November 14, 2026 research/contracts update. No deployed schema or migration exists. This is the canonical naming and behavior contract for local data, service API, and reconciliation. [Architecture](architecture.md) defines consumers and platform boundaries. The 91 [feature requirements](../output/zero-feature-parity.json) remain the acceptance baseline. All schemas below are proposed v1 product interfaces, not descriptions of Zero's backend.

## 1. Data authorities and scope

1. The protected local store is authoritative for the current device's durable user action until a sync result resolves it. A successful local command cannot depend on internet access.
2. For sync-enabled accounts, the service is the authority for accepted shared record revisions, per-account ordering, account generation, and social projection. A local pending overlay is displayed separately from its last acknowledged server version.
3. HealthKit/partner providers remain the authority for their external records. Import does not grant permission to edit a provider's record. Local user overrides are separate records with visible provenance.
4. Derived daily totals, charts, stage estimates, streaks, scores, and suggestions are rebuildable projections with algorithm/input versions. They are not new measurements and must not be synced as if independently measured.
5. No CloudKit sync is used for health records. iOS file protection is explicitly set and handled on lock/unlock; complete protection makes files unavailable while locked. Keep the minimal extension snapshot separate from the complete-protected health database. [Apple file protection](https://developer.apple.com/documentation/uikit/encrypting-your-app-s-files)

## 2. Identity and base fields

Use UUIDv4 identifiers generated on the client for user aggregates and commands. The server retains the same record IDs; it does not replace them with numeric IDs after sync. Catalog/content definitions have stable UUIDs plus immutable version strings. A device installation has a random DeviceID, not an advertising ID or hardware fingerprint. Rotating/reinstalling DeviceID does not change record identity.

Every syncable user-domain aggregate has these base fields. Local-only drafts and specialized control ledgers (consent receipts, command receipts, jobs, account operations) use their explicitly specified control fields rather than pretending to be ordinary editable domain records:

| Field | Type / rule |
|---|---|
| `id` | UUID; immutable for the lifetime of a record, including edits and tombstone |
| `workspace_id` | Local UUID partition; never accepted as server authorization |
| `owner_id` | Server user UUID derived from verified JWT; null locally before promotion; server never trusts an owner supplied by payload |
| `account_generation` | UUID fencing one logical account-data generation; server-issued on bootstrap/reset; prevents old work restoring deleted data |
| `schema_version` | Positive integer per aggregate type; unknown future versions block mutation rather than discarding fields |
| `created_at` / `updated_at` | User/device observation instants; useful context, never a conflict winner |
| `server_created_at` / `server_updated_at` | Server commit instants, null before acceptance |
| `server_revision` | Positive Int64 assigned per aggregate on accepted mutation; 0 for unacknowledged creation |
| `deleted_at` | Server/local tombstone instant or null; cannot be cleared by ordinary put/update |
| `origin_device_id` | DeviceID of creation; not a trust or ownership assertion |
| `origin` | `user`, `healthKit`, `partner`, `derived`, `catalog`, or `migration` |

Local persistence adds `local_revision` (monotonically increasing within this workspace), `last_acked_snapshot`, `sync_state`, and pending CommandID references. These fields never overwrite server authorization or become public social data. An entity's payload, local command receipt, and eligible outbox entry are committed together. The outbox delivery scope is `localOnly`, `appSync`, `externalHealthSync`, `journalSync`, `medicationSync`, or `serverControl`; local-only commands are never opportunistically sent to the server. SwiftData persistent identifiers are implementation details and never leave the persistence adapter.

## 3. Time and quantity encoding

Wire instants use a POSIX-compatible subset of RFC 3339: valid Gregorian dates in years `0001` through `9999`, seconds `00` through `59` (leap seconds are not represented), UTC `Z`, and exactly millisecond precision, for example `2026-10-20T16:00:00.000Z`. Normalize once at ingress. Time-zone identifiers are IANA strings such as `America/Phoenix`; retain `capture_utc_offset_seconds` as supporting metadata. Duration fields are integer seconds. Localized date strings are presentation only.

Business day is a Gregorian `DayKey` (`YYYY-MM-DD`) interpreted through profile `reporting_time_zone_id`. Store rule effective dates as DayKeys plus rule-zone/policy metadata; do not derive historical targets from today's settings. Device-zone travel affects only reminder rules explicitly set to `followDevice`. A manual reporting-zone change rebuilds daily grouping with a new reporting-policy revision and a preview. Challenge attempts retain their frozen zone and absolute start/end.

Wire quantities use `{ "value": "72.350000", "unit": "kg" }`: decimal strings without thousands separators, exponent notation, `NaN`, or infinity. Parse using Decimal, never localized `Double` parsing. Store canonical decimals in local mappable fields and Postgres `numeric(20,6)` where appropriate; arithmetic has deterministic round-half-even at six decimal places after conversion, not at every displayed subtotal. Quantity constraints come from the versioned metric catalog. UI rounding never overwrites the stored canonical value.

| Dimension | Canonical unit | Display options / constraint |
|---|---|---|
| Body mass / lean mass | `kg` | kg/lb; positive measured value |
| Height / waist | `m` | cm, in; positive measured value |
| Body-fat fraction | `1` | percent at display; `[0,1]` |
| Nutrition energy | `kcal` | kcal/kJ; distinguish consumed from active/resting energy |
| Protein, carbohydrate, fat, fiber, sugar, caffeine | `g` | mg/g as appropriate; nonnegative |
| Water | `mL` | mL/L/US fl oz; do not treat imperial fl oz as US fl oz |
| Steps | `count` | nonnegative integer |
| Heart rate | `count/min` | positive; resting and lowest overnight are distinct metric kinds |
| Glucose / blood ketones | `mmol/L` | Glucose may display mg/dL; use dimension-specific validated conversion. Ketones never use the glucose conversion. |
| Sleep, mindful activity, workout duration | `s` | seconds/minutes/hours at display; intervals retained |

Use HealthKit's unit conversion where appropriate; it documents glucose mg/dL versus mmol/L and preferred units. Partner conversion code must use reviewed metric-specific factors and fixtures. [HealthKit glucose units](https://developer.apple.com/documentation/healthkit/hkquantitytypeidentifier/bloodglucose)

`Completeness` is `complete`, `partial`, `missing`, or `unavailable(reason)`. A daily total includes known values and a completeness flag. Missing protein in a meal is null, not 0g. A valid zero water total can be displayed only when the selected source/entry coverage justifies it.

## 4. Aggregate schemas

Arrays below are part of their parent aggregate and share its revision unless explicitly called separate aggregates. Validate all nested payloads atomically. Store relational child rows server-side as useful, but do not allow child writes that bypass parent revision checks.

### 4.1 Profile, preferences, goals, and consent

| Aggregate | Payload fields and invariants |
|---|---|
| `profile` | `display_name`, optional `avatar_media_id`, `locale`, `reporting_time_zone_id`, `reporting_policy_revision`, `unit_preferences`, ordered `selected_pillars`, `chart_preferences`, `timer_display` (`elapsed|remaining`), `timer_layout` (`expanded|compact`). Contact email/Apple subject lives in Auth, not arbitrary profile updates. |
| `body_profile` | Optional height, goal context, activity preference and relevant user-supplied quantitative inputs, each with collection purpose and version. Dietary preferences/allergens are owned by shared context, not duplicated here. Collect only fields used by enabled features. No compulsory full date of birth for a timer; clinical eligibility can use age band and local assessment. |
| `shared_context` | One per workspace/generation: `context_revision` UUID, `coaching_tone` (`calm|direct|playful`), `nutrition_detail` (`simple|detailed`), typed declared food/cuisine/dietary preferences, `schedule_preferences`, `temporary_constraints[]`, per-field memory provenance/purpose scopes, and references to authoritative profile/goals/reminder rules/eligibility. Detailed behavior below. |
| `goal_version` | `pillar`, `target_quantity` or plan target, `effective_from_day`, optional exclusive `effective_until_day`, `rule_time_zone_id`, `method_version`, `user_override`, `rationale_code`. No overlapping effective versions for one pillar; update closes prior interval and adds new version atomically. |
| `weekly_plan` | `week_start_day`, `rule_time_zone_id`, `days[]` with selected target/rest designation, `eligibility_policy_version`, `origin_proposal_id`, `effective_from_day`. A plan edit cannot silently rewrite completed historical days. |
| `eligibility_assessment` | Local-only default: policy version, assessed instant, action-eligibility result, optional local responses, review expiry. Detailed responses are never included in normal sync, AI context, analytics, or social progress. Another device can request reassessment. |
| `consent_receipt` | Separate immutable server ledger: `kind`, `disclosure_id`, `disclosure_version`, `disclosure_sha256`, `processing_policy_id`/version where relevant, `decision` (`granted|revoked`), `effective_at`, `source_device_id`, `receipt_id`, server `consent_revision`. The server resolves authorized recipients/categories/purposes from that published version; payload booleans cannot grant permission. |

Consent kinds are `cloud_sync`, `health_import_sync`, `cloud_ai`, `cloud_photo_processing`, `private_journal_sync`, `social_progress`, `medication_sync`. Medication sync requires `cloud_sync` plus its separately disclosed category grant; it does not authorize medication data in AI. Photo cloud processing requires `cloud_ai` plus `cloud_photo_processing`; raw health import sync requires `cloud_sync` plus `health_import_sync`; journal sync requires `cloud_sync` plus `private_journal_sync`. Revoking a grant invalidates incompatible in-flight jobs and defines a visible purge action. HealthKit permission and notification permission are OS grants, not these server consent receipts.

A user can be signed in with sync disabled and use independently permitted ephemeral AI. That account has identity/generation/consent/job control records but no durable health-history sync. An unsigned local workspace needs no server account. Do not create an authenticated anonymous cloud identity just to start a local timer.

#### Shared-context values and effective revision

`shared_context` is not a free-text instruction/prompt store. Declared food/cuisine lists contain bounded user-authored names or catalog references; dietary fields contain explicitly selected preferences/allergens, with absent distinct from none. `schedule_preferences` contains structured preferred meal windows and unavailable windows (`weekday` ISO 1–7, local start/end, crossing-midnight flag, IANA zone or reporting-zone policy), planned-pattern references, and approved flexibility preferences. Existing plan targets, notification delivery rules, body inputs and eligibility remain owned by their original aggregates; reference their IDs/revisions instead of maintaining competing copies.

Each remembered field has `source` (`userDeclared|userAcceptedProposal`), `last_confirmed_at`, and `purpose_scopes[]` chosen from `planning`, `foodSuggestions`, `reminders`, `coach`. These scopes narrow use; they do not replace cloud-sync/AI consent or authorize health inferences. Coaching tone defaults to calm; missing optional dietary/food values remain missing. The app does not infer diagnoses, pregnancy, religion or ethnicity into this record.

Each temporary constraint contains stable child `id`, `kind` (`travel|shiftWork|busyPeriod|illnessOrRecovery|scheduleConstraint`), inclusive `starts_at`, optional exclusive `ends_at`, event zone, structured affected windows/allowed scheduling preferences, `source`, `last_confirmed_at`, and purpose scopes. An absent end requires an explicit visible “until I change it” choice and a reviewed reminder-to-reconfirm policy. Do not place clinical free text or a private journal note in a generic constraint. Illness/recovery can suppress or simplify guidance under reviewed policy; it cannot establish medical eligibility or cause an automatic target increase.

Every accepted context mutation generates a fresh `context_revision` UUID, separate from aggregate `server_revision`. `EffectiveContextSnapshot` includes `context_revision`, `effective_context_key`, `evaluated_at`, optional `next_transition_at`, allowed typed values, and source revision references. `effective_context_key` is SHA-256 of versioned canonical active context values plus profile/reporting-policy, goal, reminder-policy and eligibility revision references. Exclude `evaluated_at` from the hash so an unchanged snapshot does not churn. Crossing a constraint start/end changes the active values/key without modifying its raw record. All consumers resolve through one context service and record this key with proposals/projections. A late model/Watch result with an obsolete key is stale and cannot silently change a plan.

`context.patch` updates only allowlisted base fields; `context.upsertConstraint` replaces one identified typed constraint; `context.removeConstraint` removes it; `context.forget` removes explicitly selected remembered values or restores mandatory presentation defaults. Each uses the normal revision precondition. Forgetting invalidates affected recommendations/caches and purges removed content from old context payloads; it does not erase actual health history or manufacture an eligibility result. Syncing context requires its disclosed cloud-sync category; using context in remote inference additionally requires the matching AI recipient/category/purpose grant. Journal/eligibility raw responses remain excluded.

#### Immutable disclosure and processing-policy manifest

Publish append-only `disclosure_version` and `processing_policy_version` records in the catalog manifest. A version identifies its content hash, legal recipient/provider IDs (including subprocessors where applicable), permitted data categories, purposes, retention/training terms, region constraints and an immutable allowed routing-profile version. Grant UI displays that same version; `POST /v1/consents` binds its ID/version/hash, not whatever text the client happens to display. Withdraw a version by status without changing its historical contents.

Every cloud job captures the selected processing-policy/disclosure version/hash, required consent receipt IDs/revisions, actual provider/route and requested categories/purpose. The gateway and database control functions verify that all are currently permitted before dispatch, retry, fallback, result access and callback materialization. A fallback may use only recipients explicitly covered by that grant; a new recipient/category/purpose or materially changed retention requires a new published disclosure and explicit grant. Do not route a request to a different provider merely because a model or quota is unavailable. Version/hash mismatch returns `consent_required`/`processing_policy_changed` without transferring content.

### 4.2 Fasting

`fast_session` fields: `state`, `start_at`, `start_time_zone_id`, `capture_utc_offset_seconds`, optional `end_at`/`end_time_zone_id`, `target_duration_seconds`, optional `preset_id`, `preset_snapshot` (name/color/duration at selection), `plan_day_reference`, optional `end_reason` (`goal|choseToEat|wellbeing|correction|other`), `entry_method`, and optional short user note. Target changes preserve start/ID. Completed duration derives from start/end, not a separately editable duration. An active session has null end; a completed one has end > start and end <= command's observed current time, with clock-skew review as below.

`fast_preset` fields: `name`, accessible color token, `duration_seconds`, `description`, `sort_order`. Deleting it does not erase historical preset snapshots.

Each accepted account generation has at most one canonical active fast and no overlapping nondeleted canonical fasting intervals. Serialize validation under the account sync lock. Use an appropriate Postgres exclusion/unique constraint as defense in depth, including open-ended active intervals; do not rely only on a pre-insert query. Clock skew is never resolved by silently snapping an end to server time. Implausibly future/negative intervals return `clock_review_required` and preserve the local candidate for user correction.

### 4.3 Meals, nutrients, and templates

`meal` fields: `occurred_at`, `event_time_zone_id`, optional user `label`, `entry_method` (`manual|text|photo|barcode|template`), optional original description, optional `local_photo_reference` (never sent as a device file path), optional retained `media_id` only under an approved storage choice, optional `template_reference`, `components[]`, calculated `component_totals`, `total_overrides`, calculated `effective_totals`, `completeness`, `proposal_reference`, and revision rationale.

Each component: stable child `id`, `name`, optional food-database reference `{provider, food_id, data_version}`, optional barcode, `portion` `{quantity_decimal, unit, optional mass_g, source}`, `nutrients`, provenance, uncertainty flags, and `user_corrected_fields[]`. Nutrients are an explicit map of supported nutrient codes to canonical nonnegative quantities/nulls; unknown codes are rejected under v1. `component_totals` sums known components with a per-nutrient completeness flag. Energy need not equal rounded `4P+4C+9F`; label data/fiber/alcohol/rounding can differ, so retain sourced calories.

`total_overrides` is a map keyed by nutrient code. Each override contains a nonnegative `value`, `source` (`userManualCorrection|userConfirmedLabel`), `reason_code`, optional bounded user explanation/label source, `confirmed_at`, `base_component_total`/completeness, and the exact accepted component revision/hash. It does not alter or add a food component. `effective_totals[nutrient]` is the accepted override if present, otherwise the calculated component total; nutrient provenance remains visible. Display the component sum and overridden total together with a signed informational `difference_value_decimal` and plain explanation such as “Adjusted total is 20 kcal below the component sum.” That signed difference is not a nutrient quantity, food entry, or amount to add into daily totals.

When a component edit changes a nutrient with an override, the proposed revision must explicitly retain/reconfirm it against the new component sum or clear it. Reject a revision with a stale/unresolved override instead of silently preserving an unexplained mismatch. Daily charts/protein feedback use `effective_totals` and its completeness/provenance once; component detail and export retain both totals and override rationale. Shares/approved Health write jobs use the effective accepted values with user-entered/estimated provenance. There are no negative `manualAdjustment` components.

`meal_template` fields: `name`, reusable component snapshot, nutrient snapshot/provenance, optional recipe instructions, optional personal tags, and `template_version`. A changed template never changes historical meals. `meal_draft` and `estimate_proposal` are local-only by default; proposals include provider/model/prompt-schema versions, input hash, uncertainty/missing ingredients, original draft revision, and expiry. Raw provider output stays inside the adapter long enough to validate it; do not persist an unbounded response blob.

### 4.4 Habits and measurements

| Aggregate | Payload fields / rules |
|---|---|
| `water_entry` | `occurred_at`, event zone, canonical volume, `entry_method`, optional `replaces_entry_ids[]` for a reviewed daily-total correction. Adjusting exact daily total atomically tombstones replaced manual entries and inserts the chosen total; it cannot erase external data silently. |
| `restoration_entry` | Interval or instant, `kind` (`mood|journal|mindful`), optional reviewed mood code, optional duration, optional private text. Text remains local unless separate journal-sync consent. |
| `metric_sample` | `metric_kind`, start/end or instant, quantity, provenance, optional related workout, optional source note. Includes weight, sleep intervals/stages, resting heart rate, active/resting energy, workouts, glucose, and manual ketones. Invalid dimension/type pairs are rejected. |
| `weight_goal` | Optional target quantity, created/effective time, optional user-selected context; no guaranteed outcome date generated from a fixed rate. |
| `source_preference` | Metric kind, ranked source keys, reporting-policy revision; a display/aggregation choice, not deletion of low-priority samples. |

Workouts, sleep, and sample series retain raw intervals to permit deduplication and recomputation. Do not flatten a sleep stage into an independent whole-night duration or sum overlapping wrist/phone workouts.

### 4.4a Imported-metric overrides

`metric_override` is an app-created aggregate with `base_metric_id`, stable provider/source/external ID reference, `base_payload_hash`, replacement quantity/interval, reason/provenance and `review_state` (`current|sourceChanged|sourceRemoved`). `metricOverride.put` and `metricOverride.delete` are revisioned commands. A projection uses one current linked replacement instead of the base, retaining source labels. An upstream edit marks the override `sourceChanged` for explicit reconfirmation; it does not silently overwrite the user value or present the stale replacement as current. An upstream removal excludes both from current totals and marks `sourceRemoved`; intentional retention as a new manual sample requires explicit user action and a fresh ID. An erasure fence purges all scoped payloads, including overrides. Cloud transfer of linked imported information requires `health_import_sync` as well as ordinary sync.

### 4.4b Medication records and mode

The syncable records below use the ordinary owner/generation/revision fields. New fields are proposed contracts, not recovered Zero schemas. A separate local-only `medication_preferences` record owns `enabled`, initially false; it is not a profile field. `medicationMode.setEnabled` is a local-only command and the server rejects it rather than accepting it through `profile.patch`. Ordinary profile/bootstrap/snapshot/export payloads cannot reveal this flag; a new device does not infer mode from downloaded courses. Only an explicit selected local medication export may include the local preference. `medication_course` contains a bounded user-declared medication name/catalog reference, optional prescribed strength, explicit unit, start/end instants, current/past status and versioned user-confirmed schedule instructions. Course/schedule revisions have effective instants; past dose facts retain their applicable revision. Do not ship a hard-coded drug catalog, dose range or pharmacokinetic constant before O015 review.

`medication_dose` contains `course_id`, course revision, actual occurrence instant/zone, explicit status (`recordedTaken|userReportedNotTaken`), optional positive quantity for taken records, and user-entered provenance. No record means unknown; a reminder does not create a dose fact. Do not equate milligrams, micrograms, volume, pen clicks or device units. Conversion needs an approved catalog-specific mapping; unsupported units return validation/unavailable, not an inferred dose. `medication_symptom` contains occurrence instant/zone, optional course/dose reference, reviewed optional symptom/severity code and optional private note. A reference indicates user association, not causal proof.

Commands: `medicationCourse.put`, `medicationCourse.delete`, `medicationDose.put`, `medicationDose.delete`, `medicationSymptom.put`, `medicationSymptom.delete`; mode changes use local-only `medicationMode.setEnabled`. A linked reminder rule uses category `medication` and course/schedule revision. Medication reminder metadata is excluded from ordinary profile/reminder payloads, bootstrap, snapshots and cloud exports unless medication sync is independently granted; a mixed patch that attempts to include it is rejected. Deleting a course explains dependent record scope and cancels reminders atomically; retaining historical doses requires a retained historical course reference without future schedule. Mode off alone does not erase records.

These records and medication reminder details are `medicationSync` outbox scope and local-only until both sync grants exist. Purge/withdrawal, reset, deletion, conflict, cursor and replay rules apply identically. Explicit local export scope includes medication courses/doses/symptoms and source/version semantics; no medication fields enter ordinary social or cloud-AI payloads. A level estimate is a rebuildable projection keyed by drug-specific approved model, exact input revisions and evaluation instant; no model constant, numeric output or remote estimate endpoint is approved by this documentation.

### 4.5 Motivation, challenges, and content

- `achievement_award`: `definition_id`, `definition_version`, `milestone_key`, `earned_at`, `rule_time_zone_id`, `supporting_event_ids[]`, immutable `earned_fact`, optional `retained_after_correction` and `supporting_details_removed`, plus mutable `hidden_at` (null means visible). Unique once per rule/milestone. `achievement.setHidden` accepts only `{hidden:boolean}` against the award revision; the service sets/clears `hidden_at`. Hiding changes only personal collection presentation, not qualification/progress/earned date/social visibility. No health quantities in public share metadata by default.
- `challenge_definition`: catalog ID/version, title, reviewed action predicate, eligibility, fixed/rolling timing, time-zone rule, qualification policy for backfilled logs, available dates, original art/media, publication/review status.
- `challenge_attempt`: definition/version, `joined_at`, frozen zone, absolute `[start_at,end_at)` window, `state`, optional `completed_at`, qualifying event IDs, repeat-attempt ordinal. `challenge_membership` and `social_visibility` are server-mediated; local health logs are never public member rows.
- `content_item`: ID/version, media type, title, locale, original/licensed body/media references, sources, reviewer/date, withdrawn state, checksum, optional download size. Public immutable manifest; protected user records reference it.
- `content_bookmark`, `content_progress`, `content_feedback`: separate user aggregates keyed to content ID/version; completion facts survive a later content revision; bookmarks resolve to the current reviewed edition with a change notice when material.
- `guidance_proposal`: policy/model version, input references and reporting range, proposed plan/meal actions, rationale codes, missing-data flags, state/expiry. No autonomous application of the proposal.
- `coach_thread`/messages: local-only by default. Optional future durable transcript sync requires its own reviewed extension to the consent contract; `cloud_ai` is processing permission, not transcript-storage permission.
- `reminder_rule`: category, selected weekdays/times, `time_zone_policy`, optional fixed zone, enabled state, quiet hours override if explicitly allowed, and policy revision. OS notification identifiers are local delivery state, not synced records.

Projection keys for streaks distinguish `gapStreak` from `weeklyConsistency` and include the rule version, reporting policy, source watermark, and day range. The exact legacy gap endpoint fixtures are a P0 evidence-freeze item, not a guess delegated to an implementation agent.

## 5. External provenance, HealthKit import, and deduplication

`SourceProvenance` contains `provider`, `source_key`, `external_record_id`, optional external revision/sync identifier, source app/bundle/version, optional device description, captured/original units, import instant, source occurrence interval, and semantic metric kind. Restrict device descriptions to useful source labeling; do not copy unrelated provider metadata.

Local `external_record_link` maps `(provider, source_key, external_record_id, metric_kind)` to app RecordID and last payload hash. `health_query_anchor` is per device/type/predicate-window and never shared across devices. Import writes normalized records and advances the anchor in the same local transaction; save failure leaves the old anchor so the next query can retry idempotently. Anchored-query deleted-object IDs remove the corresponding imported facts and invalidate projections. [HealthKit query APIs](https://developer.apple.com/documentation/healthkit/queries)

HealthKit read set is capability-gated and selected per feature:

| Metric | HealthKit mapping / behavior |
|---|---|
| Weight, height, waist, body fat | `bodyMass`, `height`, `waistCircumference`, `bodyFatPercentage` |
| Resting heart rate | `restingHeartRate`; preserve as resting, separate from partner lowest overnight rate |
| Sleep | `sleepAnalysis`, retaining categories/stages and intervals; no automatic sum of overlapping sources |
| Activity | `stepCount`, supported `HKWorkout` records, `activeEnergyBurned`, optionally `basalEnergyBurned` with distinct labels |
| Nutrition | `dietaryEnergyConsumed`, `dietaryProtein`, carbohydrates, fat, fiber, water/caffeine only as needed |
| Glucose | `bloodGlucose`, displaying user-preferred supported units |
| Restoration | Supported mindful-session type if explicitly selected; journal text does not become a HealthKit sample |
| Ketones | Manual first; a native HealthKit quantity adapter is permitted only after the exact identifier and minimum-OS support are verified in P0 SDK checks. Never assume glucose and ketones share a type. |

Apple documents these general data and nutrition identifiers; availability and support are still checked against the deployment target. [Data types](https://developer.apple.com/documentation/healthkit/data-types), [Nutrition identifiers](https://developer.apple.com/documentation/healthkit/nutrition-type-identifiers)

Import history policy: initial guided import requests 90 days of each chosen type; user can explicitly request more available history. Incremental queries then catch additions/deletions. A manual resync re-queries a selected window idempotently; it must not reset user corrections or duplicate existing IDs. Full import is paginated/bounded and cancellable. Do not claim access to history not granted or stored by the provider.

Deduplication has two stages:

1. Exact identity/upstream sync IDs: replace known revisions, ignore unchanged hashes, process deletes. Own app-export metadata maps back to its original app record and never creates a second food/water/weight entry.
2. Overlapping equivalent sources: retain raw records, choose an authoritative source per metric/day/interval under documented preferences, and suppress duplicates only in projections. Use HealthKit statistics for suitable cumulative metrics rather than naively summing phone/watch samples. For sleep use source priority + interval union; for workouts use provider linkage or present suspected duplicates for review. Similar time/value is insufficient proof to destructively merge two records.

Server raw-import sync is opt-in through `health_import_sync`; default ordinary cloud sync includes app-created logs but excludes raw external health records and derived projections that reveal them. If enabled, exact external IDs deduplicate across devices when actually shared upstream. Do not assume HealthKit UUID stability across every export/import/provider path. Where no stable identity exists, retain source evidence and use projection-level overlap handling.

Health write-back uses separate `health_write_job` rows, including app RecordID, accepted app revision, type, payload hash, HealthKit UUID receipt, and state. For app-owned samples use a stable `HKMetadataKeySyncIdentifier` such as `<bundle>:<recordID>:<nutrientCode>` and increasing accepted revision as `HKMetadataKeySyncVersion`; Apple documents higher-version replacement. Retain original IDs through edits. Queue a delete for app-owned samples when explicitly requested; never delete unrelated provider samples. [HealthKit sync metadata](https://developer.apple.com/documentation/healthkit/hkmetadatakeysyncidentifier)

## 6. Local command and outbox contract

Every user mutation becomes a `CommandEnvelope` before persistence. A command contains:

```json
{
  "command_id": "3e1471aa-ce01-4df8-b3d0-ea80be764925",
  "device_id": "d9c44985-2825-49d8-92c1-eac60c19e09e",
  "account_generation": "7b3ed4aa-83a4-4fb2-9baa-518dcf391b15",
  "type": "fast.end",
  "aggregate_type": "fast_session",
  "aggregate_id": "eaed786e-6f22-4f80-858c-07cd92876de3",
  "schema_version": 1,
  "occurred_at": "2026-10-20T16:00:00.000Z",
  "precondition": { "kind": "revision", "revision": 4 },
  "payload": { "end_at": "2026-10-20T16:00:00.000Z", "end_reason": "choseToEat" }
}
```

`precondition` is either a server revision or `{ "kind": "after_command", "command_id": "..." }` for a local mutation depending on an unacknowledged predecessor. The server resolves the predecessor's resulting revision and still checks that no other accepted command changed it in between. Creation uses revision 0. Dependencies must be earlier commands in the same generation; cycles and missing predecessors are rejected/blocked. One aggregate's unsent edits remain ordered. Do not invent a server revision locally.

After a send attempt, the exact envelope is immutable. A retry reuses CommandID and canonical payload hash; an edited action creates a new CommandID. The server stores `(owner,generation,command_id,payload_hash,result)` and returns the original semantic result for identical retries, subject to current authorization and erasure suppression. Deleted scopes retain only the content-free receipt fields defined below. Reusing an ID with different content is `idempotency_mismatch`. Do not retry an action under a new ID merely because its response was lost.

Canonical command types:

| Aggregate | Commands |
|---|---|
| Fasting | `fast.start`, `fast.end`, `fast.updateTarget`, `fast.editInterval`, `fast.backfill`, `fast.delete`; `preset.put`, `preset.delete` |
| Nutrition | `meal.confirm`, `meal.revise`, `meal.delete`; `mealTemplate.put`, `mealTemplate.delete` |
| Habits/metrics | `water.add`, `water.replaceDailyManualTotal`, `water.delete`; `restoration.put`, `restoration.delete`; `metric.addManual`, `metric.reviseManual`, `metric.deleteManual`; `metric.importUpsert`, `metric.importDelete`; `metricOverride.put`, `metricOverride.delete` |
| Preferences/plans | `profile.patch`, `bodyProfile.patch`, `context.patch`, `context.upsertConstraint`, `context.removeConstraint`, `context.forget`, `sourcePreference.put`, `goal.setVersion`, `weightGoal.put`, `weightGoal.delete`, `plan.revise`, `reminder.put`, `reminder.delete` |
| Medication | `medicationCourse.put`, `medicationCourse.delete`, `medicationDose.put`, `medicationDose.delete`, `medicationSymptom.put`, `medicationSymptom.delete`; local-only `medicationMode.setEnabled` |
| Motivation/content | `challenge.join`, `challenge.leave`, `challenge.setVisibility`; `achievement.setHidden`, `achievement.importLocalFact` (reviewed local-history promotion only); `content.bookmark`, `content.unbookmark`, `content.recordProgress`, `content.feedback`; `proposal.accept`, `proposal.reject` |

Award creation, challenge completion, consent changes, account lifecycle, and social projection are specialized validated service/domain operations, not arbitrary client `put` commands. There is no `table.update`, SQL payload, user-controlled owner, or command that directly sets score/award/completion to a chosen value. `profile.patch` permits only documented profile fields; it cannot modify permissions/generation/auth identity.

`achievement.importLocalFact` is an explicit promotion exception for earned local history that must survive corrections/deletion of supporting records. It supplies a known original definition/version, milestone key, earned time, and the rule's minimized qualifying facts. The server re-evaluates that rule, validates uniqueness and available supporting IDs, and records provenance `importedHistory`; it never accepts an arbitrary badge name/score or a social challenge completion. Where original evidence was deliberately removed, label the retained personal award accordingly. This preserves user history without claiming fraud-proof verification of a private local event or restoring deleted health details.

Outbox states: `queued`, `inFlight`, `retryScheduled`, `blockedAuth`, `blockedConsent`, `blockedDependency`, `conflict`, `rejectedValidation`, `acknowledged`. Persist attempt count, retry-after instant, payload hash, local creation ordering, optional dependency, and safe last-error code. `inFlight` expires back to retry after an interrupted process; no command is lost by app termination. Acknowledgment records the result before deleting/compacting delivery bookkeeping.

An idempotent projection invalidation is written with the command. Derived side effects run after commit: chart/goal recalculation, motivation qualification, widget snapshot, notification reconciliation, and Health write jobs. Their job IDs derive from aggregate revision plus effect kind. A crash/retry may rerun an effect, but must not award twice, write duplicate Health samples, or schedule repeated notifications.

## 7. Server storage and transactional ordering

Use private `health` and `control` schemas for durable user records, account sync state, consent, command receipts, and change log. Expose only the narrow `api` RPC schema used by the gateway. Do not expose raw health table DML through PostgREST; otherwise a user could bypass generation/idempotency/consent checks even while RLS correctly restricts ownership.

The client authenticates through Supabase Swift with Apple, Google, or email/password under the reviewed provider flow; use PKCE where applicable and native token exchange/nonce validation where appropriate. API requests carry a verified user access JWT; the service verifies signature/issuer/audience/expiry and uses `sub` as the canonical account owner. Every private user-data read/write also requires its JWT `session_id` to match a currently live, nonrevoked session belonging to that subject, plus current account state/generation/purpose authorization. A still-unexpired token is insufficient after sign-out/revocation. Provider subjects are identity mappings; email is never authorization. Publishable project keys are identifiers, not user authorization. Secrets/service-role keys never ship in the app. Supabase documents that secret/service-role keys bypass RLS. Retain RLS and least-privilege grants for every exposed RPC path. [Supabase security](https://supabase.com/docs/guides/database/secure-data)

The approved Auth user-creation hook initializes only a minimal account/generation row. A read-only bootstrap cannot recreate absent/deleted account state from a stale access token. Tokens use non-synchronizing Keychain `kSecAttrAccessibleWhenUnlockedThisDeviceOnly`; background processing waits for unlock instead of moving credentials into a widget cache. [Apple Keychain accessibility](https://developer.apple.com/documentation/security/ksecattraccessiblewhenunlockedthisdeviceonly)

`api.apply_command` and `api.pull_changes` are audited security-invoker functions with fixed search paths, caller-scoped privileges, ownership checks, schema validation, and no dynamic SQL from payload. Every callable primitive enforces the same invariants if invoked directly. Grant only required underlying access in non-exposed schemas. Higher-risk deletion/erasure workers use a narrowly scoped administrative path tied to an authorized operation; no unrestricted service-role health CRUD endpoint. RLS explicitly rejects null ownership and checks both read ownership and new-row ownership. [Supabase RLS](https://supabase.com/docs/guides/database/postgres/row-level-security)

Enforce the live-session check inside every private RPC/read policy as well as the gateway, including pull/snapshot, bootstrap/consent state, media/jobs, exports and social projections. Use one audited narrow database helper that validates authenticated subject + `session_id` against live session state; if checking the protected Auth schema needs elevated read privileges, isolate them in that helper with a fixed empty search path/fully qualified objects and a boolean/deny result only. Do not expose Auth session rows, accept a caller-supplied session ID in place of signed claims, or make a missing session record pass. Direct RPC calls must fail immediately after revocation. Public immutable catalog access and OperationReceipt status access are separate explicitly limited paths with no private-health read. Erasure workers may finish an already-authorized deletion after its initiating session is removed; their operation-scoped capability cannot read unrelated health data or enqueue new user work.

Per accepted mutation transaction:

1. Resolve authenticated account and lock its `account_sync_state` row.
2. Verify live signed session ownership/revocation, active account status, current generation, required current disclosure-bound consent, schema version, command ownership and limits.
3. Look up idempotency receipt; return a matching previous result or reject hash mismatch.
4. Resolve revision/dependency and validate aggregate invariants, including fasting overlap and domain rules.
5. Write aggregate/children/tombstones and its new revision.
6. Increment that account's transactional `commit_seq` and append a change envelope plus durable command receipt.
7. Commit, then return the accepted snapshot/sequence.

Use a counter on the locked account row, not a global Postgres sequence as a committed-order cursor. Ordinary sequences can be allocated before another transaction commits and are not transactional commit-order evidence. Locking serializes this account's mutations and keeps a pull watermark safe. Keep locks short; inference/uploads do not run while holding database locks. [PostgreSQL explicit locking](https://www.postgresql.org/docs/current/explicit-locking.html), [Sequence behavior](https://www.postgresql.org/docs/current/functions-sequence.html)

Suggested server tables: `control.account_sync_state`, `control.devices`, `control.consent_receipts`, `control.command_receipts`, `control.account_operations`, `control.jobs`; `health.<aggregate tables>`, `health.change_log`, `health.media_objects`; `catalog.content_versions`, `catalog.challenge_versions`, `catalog.rule_versions`, `catalog.disclosure_versions`, `catalog.processing_policy_versions`; and separate opt-in `social.memberships`/`social.progress_projection`/`social.invites`. Every user table has owner/generation scope; catalog/public views contain no private records. Social queries cannot join through to health tables for client-visible output.

### Erasure of historical payloads and replay fences

A logical record delete, context-forget operation, reset or account deletion must erase/redact that scope's health/private payloads in primary and historical revisions, earlier changelog envelopes, cached command results/conflict bodies, snapshots/exports, projection caches, retry queues, in-flight job inputs/results, media/thumbnails and supporting award details. Queue invalidation and read-time suppression happen at the accepted erasure fence; physical cleanup follows the approved bounded policy. Do not keep an old meal/photo/journal/context body merely because the changelog or idempotency receipt has a longer TTL.

Retain only content-free replay facts needed by the approved retention policy: opaque owner/generation/RecordID/CommandID, revision, operation status, commit sequence, deletion marker/time and nonreversible validation hashes. They cannot contain old quantities, occurrence timestamps, notes, component names, photos, model text or reconstructable health snapshots. Repeated accepted commands for an erased scope return `already_applied` with safe IDs/status/tombstone metadata, never their former response body. If a multi-record envelope referenced deleted and retained aggregates, redact the deleted member without removing the retained members' synchronization facts.

All pull/snapshot/export/result reads enforce current erasure suppression even for an older watermark/token/cache entry, returning a content-free removal marker or invalidating the page. A client must not reconstruct erased records from historical pages before seeing the later tombstone. Clients purge affected local histories, candidates, undo data and platform snapshots when the fence arrives; an offline device cannot be remotely wiped instantly, and must apply the fence before replay/upload on reconnection. Backup restore replays the separate suppression ledger before serving any data. Content-free replay protection is not an exception permitting retention of deleted health payloads.

## 8. HTTPS API v1

Paths are relative to a configured service base URL. With Supabase Edge Functions the deployment may mount that base at `/functions/v1/service`; clients still consume the same relative `/v1/...` contract. A deployment proxy must preserve authorization and request IDs. Do not hard-code production hosts into domain code.

Raw JSON ingress must reject duplicate decoded object-member names at every nesting depth, non-JSON numeric constants, and fractional or exponent numeric tokens that overflow binary64 to a non-finite value before schema validation, authorization, or processing. Plain integer tokens are limited to 1,024 decimal digits, excluding a leading minus; endpoint schemas impose their own field-specific bounds. Unpaired UTF-16 surrogate escapes are invalid in all strings and keys. Escaped-equivalent member names count as duplicates; schema validation after parsing cannot establish this rule.

All private user-authenticated routes enforce JWT ownership and live `session_id`/revocation state; operation/job/media IDs are not capabilities by themselves. Every mutation includes `account_generation`, a unique idempotency/command ID, and content-type/schema version. JSON field names are snake_case; command type strings preserve the camel segments listed above. Export actual schemas and examples to `Contracts/` in P1 before separate client/backend agents implement them.

Every AI route and AI-purpose upload additionally includes a `processing_binding` object: `processing_policy_id`, `processing_policy_version`, `disclosure_id`, `disclosure_version`, `disclosure_sha256`, required consent receipt IDs/revisions, requested data categories and purpose. Include `operation_id`, relevant input revision/hash and effective context key in the job envelope. The server derives and validates allowed recipients/actual route from the immutable manifest; client fields cannot expand the grant. A route without a valid matching binding fails before content transfer or provider dispatch.

| Route | Request -> response contract |
|---|---|
| `GET /v1/bootstrap` | Authenticated, no health payload. Return `account_status`, current `account_generation`, server time, minimum supported schema/app versions, consent receipts/revisions, capabilities, device-registration requirement, and opaque initial cursor. It must not create a deleted account from a stale JWT. |
| `POST /v1/devices` | Register installation/public APNs metadata under authenticated owner; return device receipt. No hardware identifiers. |
| `POST /v1/consents` | `{account_generation, receipt_id, kind, disclosure_id, disclosure_version, disclosure_sha256, processing_policy_id?, processing_policy_version?, decision}` -> authoritative bound receipt/current consent revision. Server resolves allowed recipients/categories/purposes; invalidates incompatible jobs. Grant must follow that exact published UI disclosure. |
| `POST /v1/sync/push` | `{account_generation, commands:[...]}` maximum 50 commands and 512 KiB decoded JSON -> ordered per-command results. Validate dependent order. One failed command does not falsely acknowledge its dependents. |
| `POST /v1/sync/pull` | `{account_generation, cursor, limit<=200}` -> stable `changes[]`, `next_cursor`, `has_more`, `snapshot_watermark`, server time. Requires persistent sync consent. |
| `POST /v1/sync/snapshot` | Begin or resume bounded full snapshot at a consistent watermark after cursor expiry/new device; return snapshot token, pages, and tail cursor. No unbounded all-history response. |
| `POST /v1/media/uploads` | `{account_generation, operation_id, purpose, mime_type, byte_count, sha256}` -> owned upload ID, short-lived scoped upload URL, max bytes, expiry. Raw photo processing requires its separate consent. |
| `POST /v1/media/{id}/complete` | Validate actual size/type/checksum/ownership/current generation; finish staged upload or reject. Processing uses server-validated media, not an arbitrary caller URL. |
| `DELETE /v1/media/{id}` | Idempotent owned deletion; revoke download references, erase staged/retained object according to policy. |
| `POST /v1/ai/meal-estimates` | `{account_generation, operation_id, draft_id, draft_revision, input_kind, text_or_owned_media_id, locale, optional permitted food preferences}` -> `job_id` and state; no automatic meal write. |
| `POST /v1/ai/meal-corrections` | `source_mode=serverRecord` with owned meal ID/server revision, or `source_mode=clientSnapshot` with bounded transient component/override snapshot, local revision and canonical input hash; plus reviewed instruction and disclosure/policy binding -> proposed revision job. Sync-off mode uses clientSnapshot and never creates/fetches implicit durable health history. |
| `POST /v1/ai/coach-replies` | Explicit current message + permitted bounded tool summaries + policy version -> supported response job/proposed actions; no unrestricted data access. |
| `GET /v1/jobs/{id}` | Owned current-generation job status and, if ready, expiring structured result; raw provider output/prompts excluded. |
| `DELETE /v1/jobs/{id}` | Idempotent cancel/purge result; best-effort provider cancellation; revoke any later callback's ability to store/apply a result. |
| `GET /v1/catalog/manifest` | Public immutable reviewed content/rule/challenge metadata, version/ETag; no private personalization or health data. |
| `POST /v1/challenges/{id}/invites` | Authenticated explicit opt-in -> short-lived invitation token for native sharing; no contacts upload. |
| `POST /v1/challenge-invites/{token}/accept` | Authenticated intentional join; return frozen attempt/membership and visibility choice. A link open alone does not join or reveal private details. |
| `GET /v1/challenges/{id}/participants` | Caller must have appropriate membership; return only consenting members' limited social projection. |
| `POST /v1/exports` | Optional cloud export job with selected scopes; local export needs no server. Return expiring owned operation reference. |
| `POST /v1/account/reset` | Recently reauthenticated, explicit confirmation, operation ID + expected generation -> durable reset operation/new generation; account retained. |
| `DELETE /v1/account` | Recently reauthenticated, explicit confirmation, operation ID + expected generation + `operation_receipt_token_sha256` -> deletion operation receipt; blocks other new work immediately. |
| `GET /v1/account/operations/{id}` | Owned operation status and safe completion receipt; deletion status can also use the narrow OperationReceipt credential specified below after Auth deletion. |

Push result statuses are `accepted`, `already_applied`, `conflict`, `invalid`, `blocked_dependency`, `consent_required`, `generation_mismatch`, and `account_unavailable`. Accepted results include CommandID, aggregate ID/revision, resulting canonical snapshot or tombstone, and commit sequence. Conflict results include safe reason plus authoritative snapshot/revision and related conflicting record IDs; they never include another user's data.

Errors have `{error:{code, message_key, request_id, retryable, field_errors?}}`; do not send SQL/provider exception strings. HTTP 401 means authenticate/refresh once, 403 means denied scope/consent/ownership, 409 means revision/generation conflict, 410 means expired cursor/resource, 413 means too large, 422 means invalid payload, 429 includes Retry-After, and 5xx permits bounded retry. Batch push can return HTTP 200 with per-command business conflicts. Never interpret partial 200 as all acknowledged.

Exact route/auth library/deployment versions are locked during P0/P1. Supabase issues short-lived access tokens and refreshes sessions; the app must serialize refresh and must not retry a mutation using a different CommandID after a 401. All private user-data reads/writes check live session/account state rather than trusting signature validity alone; account reset/deletion additionally require recent reauthentication. [Supabase sessions](https://supabase.com/docs/guides/auth/sessions), [JWT documentation](https://supabase.com/docs/guides/auth/jwts)

Before submitting deletion, the client generates a cryptographically random 256-bit `operation_receipt_token`, durably stores it device-only with the operation ID, and sends only its SHA-256 digest in the recently authenticated deletion request. The server binds that digest to the accepted operation and returns operation ID/expiry; an identical retry retains the same digest. This prevents a lost initial response from stranding status access after Auth deletion. The status route accepts `Authorization: OperationReceipt <token>` only for that one deletion operation, returning operation state and completion time without health, identity, or account access. It cannot call any other route. Proposed token expiry is 90 days to match the minimal deletion-receipt policy; P0 approves that retention. Invalid/expired tokens return the same safe unavailable response. Never put it in a URL, analytics, or email automatically.

## 9. Pull, snapshot, and retry algorithm

Cursor is an opaque signed token binding account, generation, commit sequence, and protocol version. It is not a client-supplied arbitrary SQL offset or a timestamp. Reject a cursor for another account/generation. Each pull selects a committed watermark and pages changes `after_seq < seq <= watermark` in ascending sequence order; a multi-record command uses one envelope with all its affected aggregates. Do not split a parent/child mutation across partial visibility.

Apply each received change batch, canonical base snapshots, and advanced cursor in one local transaction. Reapply still-pending local commands over the new base through domain validation, never by wholesale replacing a screen draft with the remote row. Do not advance the cursor if decoding/store save fails. Compatible duplicate changes are harmless.

Per foreground/reconnect sync pass:

1. Wait for protected-data availability; confirm active workspace and signed-in account.
2. Refresh/bootstrap if needed; compare generation/status/consents.
3. Pull existing remote changes before pushing stale local edits.
4. Push ready commands in causal order, with bounded batch size; persist every result and conflict.
5. Pull through the returned server changes; rebuild invalidated projections.
6. Publish sync status and minimal platform snapshot. Return control after a bounded pass; schedule continuation instead of blocking the UI.

Use exponential retry with jitter, a 1-second initial delay and 5-minute maximum, respecting a longer server Retry-After. These are product defaults to centralize, not timing guarantees. Connectivity changes can trigger an earlier bounded retry. Authentication, consent, generation, and validation failures require their corresponding resolution; they must not generate infinite retry traffic. Realtime/APNs may be a wake-up hint; the durable cursor protocol is the source of truth.

The nondeleted changelog synchronization window is initially 90 days, subject to P0 retention approval. Deletion/forget/reset immediately makes affected old payloads unservable and redacts them as specified above; 90 days is not a grace period to retain/read erased health content. A device whose cursor is too old receives `cursor_expired` and must bootstrap a full snapshot. Snapshot pages use one consistent watermark except that current erasure fences always take precedence; then pull the tail. Preserve unrelated pending local commands separately and resolve them against the new base before sending. Content-free tombstone identity fences remain under the approved replay policy while the generation exists so an old explicit RecordID cannot be recreated; a reset rotates generation instead of retaining old health payloads forever.

## 10. Conflict policy

No universal last-write-wins by device clock. Use compare-and-set revisions, preserve user candidates, and show field-level review where meaning would change.

| Conflict | Required behavior |
|---|---|
| Same CommandID sent twice | Return original semantic result while its scope remains readable; after erasure return content-free applied/tombstone metadata. Do not reapply, reveal erased payloads, award or write Health twice. |
| Independent new meals/water/manual measurements | Distinct IDs coexist. Do not deduplicate legitimate repeated entries by equal time/value alone. |
| Concurrent edits of one meal/fast interval/goal | Preserve local candidate and authoritative server version. User chooses/reviews merged values; resolution is a new command against current revision. Never sum targets or portions automatically. |
| Disjoint benign profile patches | Server may merge only allowlisted independent fields using per-field expected values/revisions; otherwise conflict. A stale whole-profile snapshot cannot reset newer preferences. |
| Competing active fasts from offline devices | First accepted valid session is canonical. Preserve other candidate as a conflict, disable creating another local active candidate, and show a review that can discard the accidental start or explicitly end/edit canonical then backfill a valid interval. Do not concatenate or silently extend a fast. |
| End for a previously active fast while another revision exists | If same already-recorded end, return idempotent success. Otherwise show authoritative end/target and proposed end; a new command resolves. Ending locally remains available, while server sync can remain in conflict. |
| Delete versus edit | Tombstone wins ordinary retry/update. An erasure fence removes affected candidate/undo/old response payloads; retain only a safe notice that an unsynced edit was discarded by deletion. Do not preserve the erased values for recovery/export. An intentional later new entry requires user-provided values and a new record ID. |
| Upstream source edit versus local correction | Update imported base; retain the linked `metric_override` with provenance and mark it `sourceChanged` until explicitly reconfirmed. Removed sources and erasure follow section 4.4a. |
| Goal change | New effective goal version; completed historical days keep their target version. No edit of today's target silently changes last month's charts. |
| Reset/delete versus late command/upload/job callback | Generation/account-state mismatch rejects work and purges incompatible ephemeral objects. No resurrection. |

Local conflict candidates are not normal active/history records and do not count toward charts, streaks, awards, Health export, or social projection. The UI can see why an action is pending and recover submitted values for ordinary revision/network failures. Erasure is the explicit exception: purge affected candidate contents and explain the content-free outcome. Never discard an unrelated candidate merely because its server request failed.

## 11. Media, ephemeral inference, and consent fences

Local photos are app-private, metadata-stripped copies; never retain arbitrary external library file paths as durable references. Decode and re-encode accepted image formats, limit resolution/bytes under centrally versioned policy, and persist the draft before attempting upload. Upload/AI cancellation leaves the user able to continue manually.

Media upload stages: `created -> uploaded -> validated -> processing -> consumed -> deleted`, with failure/cancel branches. All object paths are server-issued and owner/generation-scoped; never accept another bucket URL or caller-chosen public URL. Upload authorization and completion check live session, current generation, erasure fences and exact disclosure-bound consent; a completion callback checks the same job authorization/policy binding again before materializing a result.

Cloud job state: `queued`, `running`, `ready`, `failed`, `cancelled`, `expired`. Store safe operational fields separately from transient inputs/results. Default transient raw photo/input/result TTL is 24 hours maximum, with earlier deletion after use/cancellation where possible. This is a proposed product retention cap needing P0 approval, not a promise already delivered by a chosen provider. Third-party retention/training terms and deletion ability must be verified before choosing a provider.

Sync disabled + cloud AI granted means transient processing only: do not insert the resulting meal into server health tables. The client can accept it into its local store. Sync enabled still does not authorize raw-photo retention or coach-transcript storage. Each async job captures initiating session ID, account generation, immutable disclosure/processing-policy version/hash, required receipt revisions, actual allowed route/recipients/categories/purpose, effective context key, draft/meal revision, and input hash. Dispatch/retry/fallback, callback handling and result reads recheck current session/account/generation/consent/erasure and policy compatibility. A scoped worker may finish technical cleanup after session revocation, but cannot make an invalidated result readable/applicable. Invalidated jobs return a safe expired/revoked outcome and purge content rather than appending it after deletion.

For `clientSnapshot` corrections, require authenticated ephemeral processing permission without requiring durable sync. The client sends only the necessary current component names/portions/nutrients/explicit total overrides, not journal text, unrelated records or device paths. Versioned limits bound components, strings, nutrients and total request bytes; P0/P1 freezes those values in shared JSON Schema. Include meal/draft ID, `local_revision`, `input_snapshot_sha256`, effective context key and correction instruction. The gateway validates the bounded snapshot and hash but never treats the caller's ID as proof of a server record or silently queries one. The structured proposal echoes that base reference. Before local acceptance, recompute the canonical input hash and require the same local revision/context; otherwise present a stale-proposal review. A retry uses the same operation ID/hash; changed input needs a new operation. Transient snapshots/results follow the 24-hour maximum and earlier deletion rules.

## 12. Account promotion, sign-out, reset, deletion, and export

### Promotion and device isolation

Starting local-first creates one protected workspace. Signing in does not automatically upload it. Show a merge preview, obtain sync consent/scopes, then stamp the server owner/generation while preserving RecordIDs. Pull existing account data first and surface fasting/goal conflicts before import. Promotion is resumable using a migration/operation ID. Never merge workspaces merely because display names or emails match.

Promotion does not rewrite an already-attempted envelope to a new generation. Create new import commands from the reviewed current aggregate snapshots, preserving aggregate IDs and original occurrence/creation provenance, with fresh CommandIDs and server-generation preconditions. Local-only command receipts remain local audit facts. If an account previously had sync disabled, re-enabling sync performs the same reviewed diff against the last acknowledged base; no automatic replay of all local historical actions. Scope-filter journals/external imports before creating any wire command.

Apple, Google, and email/password are planned in the full release baseline (D009); Apple/email may be completed first. Each provider and linking/enrollment route remains disabled until its account-takeover-safe policy is verified. Do not depend on automatic same-email linking as product ownership proof. Email verification, reset, credential revocation, provider subject/audience checks, and recent authentication follow the security specification. No Supabase anonymous account is created for guest/local use.

On sign-out, stop sync, clear credentials, cancel account-scoped jobs and surface activities, purge the signed-in account's local cache/snapshot, and establish a fresh empty local workspace only if requested. Unsynced changes require an explicit choice to retry, export locally, or discard before cache removal. Do not leave the previous user's health history visible to the next sign-in. Sign-out does not delete externally stored HealthKit records.

### Reset

Reset removes accrued health/activity/history, current plans/goals, motivation records, private content activity, social attempts, raw media, and pending jobs in its stated scope, while retaining identity and minimal nonhealth settings/consent state specified in the confirmation preview. It rotates generation and creates a durable operation receipt before erasure. Do not keep old health data in an indefinitely retained reset archive.

The server marks resetting and blocks ordinary mutations, rotates the generation, cancels jobs/revokes media, erases scoped data/projections and historical payload copies, and marks ready. Offer any desired export of unsynced candidates before destructive confirmation; after accepting the reset fence, purge old-generation candidates/outbox/undo contents rather than preserving them in a recovery archive. Offline reset of a synced account can clear local data immediately but cannot claim server completion; keep a minimal content-free pending reset intent and block uploading the old generation until authenticated reset resolves. Local-only reset simply creates a fresh workspace/generation and deletes the old local partition.

### Account deletion

Delete transitions `active -> deletionRequested -> deleting -> deleted`. The initial accepted operation fences access/new work before asynchronous erasure. Purge server health, media, social memberships/projections/invitations, AI inputs/results, devices/APNs tokens, and auth identity according to the approved deletion policy. Old valid-looking JWTs must fail account-state/generation checks. A minimal deletion receipt/access mechanism is narrowly scoped and cannot restore the account.

Client deletion has explicit `localClearedPendingServer`, `reauthenticationRequired`, `serverAccepted`, and `serverComplete` presentations. After the user confirms deletion while offline, immediately stop sync/AI/media/social transmission, cancel pending effects and clear the local account health partition, outbox payloads, media/caches/undo data, Watch/widget snapshots and sensitive notifications. Preserve only a device-protected deletion control intent (operation ID, target account/generation reference, receipt-token digest/token, requested time and status), with no health values; purge ordinary account credentials and require fresh authentication to that same account before submitting the server deletion. Another sign-in cannot consume that intent for a different account. A newly started local workspace has a new identity and is never merged into the pending-deletion generation.

The pending intent is not a server receipt and is not evidence that remote data were erased. Show that remote deletion is pending and requires reconnection/reauthentication; do not restore health history while authenticating solely to submit it. If the same account's generation changed meanwhile, show the mismatch and require fresh confirmation before targeting its current generation; never silently rebind a stale destructive intent. Once the server accepts, store its narrow operation receipt and poll only its permitted status path. If acceptance never occurs, keep truthful pending/recovery UI; do not silently mark remote completion after a timeout. Declining/cancelling before the destructive confirmation leaves records unchanged; cancellation after local clearing cannot recover the erased local content from a hidden queue.

Proposed operational retention: content-free security logs up to 30 days and encrypted backups up to 35 days, pending P0 provider/region/legal verification. Backup restoration must replay deletion/reset fences before any restored data becomes available; a backup is not permission to recreate deleted records. Document expected completion windows and legitimate retention exceptions accurately in the user-facing policy. Never report instant total physical erasure if a backup or contracted provider retention window still applies.

Externally stored Apple Health data is separate. Offer a deliberate option to delete app-owned Health samples where technically authorized; explain that other providers' records remain managed in Health/their source. App account deletion must still work if Health permission is denied or the device is offline.

### Export

Local export is available without payment or an account. Produce a ZIP with `manifest.json`, versioned JSON files per aggregate, optional CSV summaries, content/rule references, and user-selected media. Manifest records schema versions, exported instant, reporting zone, canonical/display units, included/excluded scopes, provenance semantics, and pending/conflicted status. Machine-readable data preserves UTC instants and event zones; CSV is an additional convenience, not the only lossless format.

Default export includes profile, app logs, goal/plan history, confirmed meals/templates, achievement facts, challenges, bookmarks/progress, available consent-receipt history and eligible derived summaries. Private journal, raw imported metrics, medication records and media are explicit scope choices. A derived summary is a permitted user-facing value such as a daily total or consistency result, with its rule/model version, input revisions, reporting interval, generated-at time, coverage and provenance. It is never a new measurement. Omit a derived value if it would reveal an excluded category; do not recover excluded inputs through chart caches or award details.

Consent history contains only the account's available disclosure/policy identifiers, versions/hashes, kind, decision and effective time, plus when that evidence was last obtained. A guest export states that no server consent receipts exist; an offline export labels cached history and its last successful capture time rather than claiming complete current server state. Preserve original event/capture timestamps and source-import times separately from export/generated-at time. The manifest records unavailable or excluded scopes; absent evidence is not fabricated as an empty verified history. Receipt export never contains JWTs, session/recovery credentials, deletion operation tokens, provider secrets, internal security logs or another person's identity.

Share/export uses native preview and share sheet, not automatic email. Temporary local archives are protected and removed after the controlled share lifecycle. The v1 ZIP/JSON format is an unencrypted portable export, not an implemented backup/restore service or an end-to-end encrypted vault. File protection of our temporary copy does not secure a copy after it leaves the app; the chosen destination/recipient controls it. No automatic iCloud health-data backup is added. Candidate restoration and any separately reviewed archive encryption are governed by section 14.3.

## 13. Migration and compatibility rules

SwiftData schema migrations are versioned and tested against actual prior store fixtures; a new `@Model` is not an implied safe migration. Back up locally only into a short-lived protected, backup-excluded migration recovery area; purge after success. On failure preserve the original and present recovery/export/support, never silently recreate an empty store. File protection and no-CloudKit/backup exclusions must also apply to SQLite sidecars, attachments, and migration artifacts.

Server migrations are additive/expand-contract first. Deploy server acceptance for old/new DTO versions before changing clients; migrate data; only then retire old fields after an explicit supported-client policy. A server minimum-version response can block incompatible sync, but must not disable local ending of an existing fast or local export. Unknown aggregate schemas do not get decoded into lossy defaults and sent back.

Contract changes require updating this document, JSON Schemas/OpenAPI, Swift/TypeScript DTO fixtures, database validation/RLS, migration fixtures, and the relevant requirement IDs together. P0/P1 locks exact tool versions and baseline fixtures; clinical formulas, data retention, stage models, and provider capabilities remain reviewed decisions rather than implementation-agent inventions.

## 14. Roadmap data contracts

These are canonical design constraints for the [product roadmap](product-roadmap.md), not deployed schemas or new v1 endpoints. R02/R03/R04/R08/R09 and later R11 translations require scope promotion into assigned requirements/work packages before implementation. R01/R05/R06/R07/R10/R12 and R11 cuisine evaluation deepen existing requirements; any new field or command still needs P0 contract approval and ordinary additive migration/compatibility evidence. Candidate names below are prospective record roles, not permission to send unknown command types to the v1 gateway.

### 14.1 Batch recipes and portions (R02)

A candidate recipe has a stable identity and immutable version snapshots. Each version contains a user label, ordered ingredient components, optional preparation instructions, source food/database version references, portion quantities/units, explicit ingredient state (`raw`, `cooked`, `asPackaged` or `unknown`), supported nutrient values/completeness, and provenance for each value. Editing creates a new version; referenced prior versions remain available unless their scoped data are erased. A recipe is not interchangeable with a consumed meal or the existing meal-template aggregate.

Batch yield records a positive user-confirmed serving count and/or final edible mass with unit, source and confirmation time. Raw ingredient mass, cooked edible mass and volume are distinct. Use a known compatible mass or explicit serving fraction for scaling; a volume-to-mass or cooking-yield conversion requires its recorded, reviewed source. Never infer a density, water-loss factor or nutrient-retention factor from a dish name. Missing yield produces a clarification/manual portion route, not a manufactured serving size. Deterministic nutrient arithmetic preserves null/partial values and existing rounding rules; calculation precision does not imply measured nutrition.

Logging a portion creates a new meal with consumed instant/zone, recipe ID/version reference, immutable component/provenance snapshot and the selected fraction/mass/servings. Updating the recipe later leaves that meal unchanged. Multiple portions share a recipe reference, not record IDs. Recipe deletion must explain referenced history and remove private recipe-only payloads without silently deleting independently confirmed meal snapshots; all scoped erasure rules still apply. QA must reconcile batch totals and fractions, raw/cooked mismatch, partial nutrients, later recipe edits, relogs and deleted references before this candidate is promoted to implementation.

### 14.2 Voice and nutrition-label capture (R03)

Extend the local draft contract only through an approved schema version. A capture proposal records input kind, capture time, original draft revision, bounded recognized text, language/locale, adapter/model/version, source-region references where available, uncertain fields and parsed candidate portions/nutrients. Recognition is evidence to review, not a confirmed manufacturer label or automatic meal. Preserve conflicts between per-serving/per-100-g values, servings per package, consumed amount, decimal punctuation and units; ask the user to resolve them before confirmation. Do not overwrite sourced barcode values with OCR without a reviewable difference.

Capture begins only after a deliberate action. Microphone permission is requested just in time, separately from processing permission. Validate on-device transcription/OCR capability and locale support; unavailable or denied capture retains the draft and manual route. Raw audio has no default durable retention: keep a bounded protected temporary capture only for the current operation, delete on completion/cancel, and preserve the editable text draft only when selected by the user. Strip image metadata and crop/preview label regions where practical; labels, recognized text and audio are untrusted content under the existing model-input rules.

No current `cloud_ai` boolean authorizes remote audio. Any remote transcription requires a new reviewed audio category/purpose, exact recipient/retention disclosure and consent-contract extension before implementation or upload. Remote label extraction likewise needs a reviewed purpose/routing binding and, for images, the applicable photo-processing grant; an existing grant is usable only if its immutable disclosure explicitly covers that same purpose/category/recipient. A user must choose the remote route; local failure cannot select it. Audio/label capture never opens medication, HealthKit, journal or other longitudinal data to an AI provider. Cancellation/revocation/generation changes invalidate late results using draft revision/input hash/context checks. There is no approved raw-audio endpoint, retention period beyond transient local capture, or provider in this proposal.

### 14.3 Supported import and local archive restoration (R04)

Support only explicitly documented, tested file formats/versions using user-selected files. Availability of another app's export must be demonstrated with authorized samples and format evidence; do not promise that arbitrary Zero exports or arbitrary CSV columns are understood. A bounded adapter normalizes a declared source into candidates. Validate manifest/schema version, declared file counts, expanded size, per-record limits, types, units, timestamps/zones and checksums before applying anything. Reject path traversal, unsafe archive links, nested archive bombs, unsupported encryption and executable content. A checksum verifies byte consistency, not ownership or trusted origin. No arbitrary remote URL fetch, script, model instruction or archived command can execute.

An import operation records an operation ID, current workspace/generation, format/adapter version, selected source namespace, file fingerprint, parsed-record count, scope selections, candidate-to-source mapping and resumable progress. Preserve original source IDs where available, capture/event/import times and provenance. Deduplicate stable source namespace/record identities through an import ledger; changed source payloads become explicit revision/conflict candidates. For formats without reliable IDs, show suspected duplicates for review rather than merging equal timestamps/values. Renamed/reselected files and interrupted retries cannot silently add another copy of an already accepted batch.

Preview accepted/invalid/duplicate/conflicting counts, selected sensitive categories, date/unit interpretation and representative rows before committing. Fasting candidates must pass current interval/overlap validation; archived active sessions do not automatically start a current fast. Imported estimates retain estimate provenance, and an archived confirmation does not establish clinical truth. Imports cannot grant Health write-back or manufacture social challenge completion. Reports/awards imported from outside the app are not authoritative qualification facts. Existing app award promotion uses only the separately reviewed `achievement.importLocalFact` path where applicable.

Stage normalized candidates in protected, backup-excluded local storage. Staging may use bounded transactions, but staged rows are invisible to normal history, totals and side effects. Immediately before activation, recheck the workspace/generation, selected scopes, current records and all conflicts; a changed base returns to review. Atomically activate the logical local batch with its accepted domain mutations, eligible outbox entries, operation receipt and projection invalidations. A resumable activation must use a reviewed durable commit-marker design that exposes either the accepted batch or none of it; it must not claim all-or-nothing behavior over a series of visible partial writes. Bound import size to the tested activation strategy. Server synchronization then uses ordinary per-command receipts and may be partially pending; local atomic activation is not a promise of a distributed atomic server batch.

Cancel before activation removes staging without changing history. Resume binds the same operation, file fingerprint and current ownership/generation; changed input needs a new preview. After activation, optional undo is a reviewed compensating operation: preview affected records, require unchanged imported revisions, and apply normal delete/erasure semantics. Later edits, shared effects or consumed recipe references require explicit conflict resolution, not blind rollback. Never restore overwritten historical payloads or erased data to make undo convenient. A partial remote undo remains visibly pending until acknowledged.

The current local workspace and authenticated account determine ownership. File-supplied owner IDs, generations, remote revisions, consent receipts or identifiers are not authorization. Archive IDs are source provenance; map to fresh current record IDs unless a validated same-workspace/current-generation reconciliation path proves the existing identity. Never replay archived outboxes, command IDs or receipts; never restore credentials, sessions, cloud permissions, Health permissions, clinical eligibility, medication-mode selection or partner connections. Consent receipts may be imported only as clearly labeled historical evidence and cannot become grants. Eligibility is reassessed and sensitive scopes are selected anew.

Known tombstones, reset/deletion generation fences and current erasure instructions prevail over an archive. A routine restore cannot reattach an erased generation or bypass known deletion by assigning new IDs. Explain rejected erased scopes; do not automatically reinstate them. A user's separately retained external copy cannot be remotely erased or guaranteed detectable as historical content; never promise otherwise. Device replacement for active account data follows current bootstrap/snapshot/consent checks, while guest file import remains local and cannot implicitly create an account or upload records.

The current export is unencrypted. Do not label it a secure backup, store it automatically in iCloud, or imply restoration already works. If a protected portable archive is selected later, specify a vetted platform/standard cryptographic container, key/recovery UX, threat model and interoperability tests through a separate reviewed decision; no custom encryption protocol or implied recovery without the key. Delete app-controlled staging and temporary archives after cancellation/completion under the approved bounded cleanup policy. Purge retained staging on relevant reset/deletion/withdrawal and test interrupted parsing, activation, low storage, repeated restore and account switching before implementation verification.

### 14.4 Meal planning and grocery lists (R08)

A candidate meal-plan item has its own ID/revision, planned day/time policy, meal or immutable recipe-version reference, intended portions, optional user label and planning status. A grocery list is a separate versioned snapshot of selected plan/recipe versions with normalized ingredient quantities, units, completeness, provenance and explicit manual changes. Combining ingredients requires compatible identity, preparation state and units; no guessed mass-volume conversion or merged allergen interpretation. Later recipe/plan changes make the shopping snapshot stale and offer a reviewable refresh instead of silently replacing checked items or substitutions.

Plan selection, shopping check-off and preparation never create consumed meals or affect nutrition totals, streaks, challenges or Health write-back. Logging consumption requires a new meal confirmation with actual time/portion; it references the plan version without changing historical plans. Separate deletion scopes explain whether plan items, grocery snapshots or actual meal records are affected. Sync, if later enabled, follows ordinary owner/generation/revision/category contracts; these candidates add no automatic household sharing or purchase action.

### 14.5 User-selected reports (R09)

A report request is local by default and contains selected date range/reporting zone, permitted category choices, visible field/redaction choices and a snapshot of contributing record/rule revisions. Generate a deterministic factual report model containing selected observations, units, source/estimate labels, coverage/gaps and generation time. Provide an accessible on-screen preview and an accessible exported document with meaningful reading order and text/table alternatives. No diagnosis, inferred medication adherence/efficacy, weight-loss forecast or unsupported causal conclusion is generated.

Journal text, medication, raw imported health records, photos and weight each require explicit inclusion controls; their absence cannot be leaked through a derived chart, title, filename, metadata or summary. No automatic email, clinician portal, social upload or AI analysis is introduced. The user chooses a destination through native sharing. Changes/deletions during generation invalidate the snapshot; refresh/reconfirm before sharing rather than exporting a now-erased cached payload. Protected temporary reports follow export cleanup and scoped erasure; destination copies cannot be recalled. Cloud reporting or durable shared-report links would be separate purpose/authorization/retention extensions, not an implementation shortcut.

### 14.6 Existing-feature upgrades (R01, R05, R06, R07, R10, R11, R12)

- **R01 adaptive schedules:** extend the existing typed schedule/temporary-constraint contract, not a second planner. Every proposal identifies the effective context key, plan/eligibility revisions, accepted effective date and before/after changes. User-declared shifts, travel and busy periods never authorize calendar scraping or clinical inference. Expiration/rejection invalidates obsolete guidance consistently.
- **R05 elective non-fasting and maintenance:** a user may choose an experience preference without being medically ineligible. Record that preference in shared context through reviewed fields, separately from eligibility, weight goals and medication mode. Suppress unwanted fasting/weight prompts across features without deleting history or inventing zero goals. Choosing fasting again never bypasses current eligibility.
- **R06 completed experiment reviews:** extend the weekly-review contract with a versioned accepted question/action, intended observation window, baseline/input references, user-selected observation and a subsequent completion/review record. A review references the original proposal/context/plan and records coverage, interruptions, uncertainty, user reflection and keep/change/stop decision. Late edits invalidate affected derived observations and require refreshed interpretation; they do not rewrite the accepted original plan. An incomplete window has an explicit incomplete/declined result. Self-observation is not a controlled clinical experiment or causal claim; any new recommendation needs a separate accepted proposal. Final field/command fixtures are frozen with the existing `enh.weekly_review` contract before implementation.
- **R07 comeback:** derive return eligibility from current records and effective context; retain the chosen small next step and any reviewed schedule change through existing proposal/plan commands. A dismissed prompt cannot recur merely through another channel. No lapse creates a compensatory target or rewrites earned history.
- **R10 explanations:** a derived explanation references contributing records/revisions, source/estimate class, rule/model version, reporting window, coverage and limitations. Removed inputs are suppressed and cached explanations invalidated. The view cannot expose excluded journal, medication or imported-health categories through an explanation.
- **R11 cuisine evaluation and later languages:** evaluate declared dish/cuisine/portion groups with source/versioned benchmark evidence. Preference declarations are not demographic or clinical inferences. Translation requires reviewed content/copy, locale-specific capture/units/accessibility tests and approved territories; changing locale never converts stored values or silently changes source semantics.
- **R12 data status:** aggregate read-only local commit receipts, outbox states, last source attempts/successes, current grants and local export receipts with their capture times. Distinguish on-device saved, queued, server acknowledged, blocked/conflicted, source stale and unavailable evidence. An export receipt states what was generated/shared, not whether a recipient retained a usable backup. Show dates/known counts and honest unknown states; no invented percentage or restoration guarantee. This read model cannot update a record, approve consent or become a second sync authority.
