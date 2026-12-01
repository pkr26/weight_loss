# Product and design contract

Status: proposed implementation specification, refreshed November 14, 2026. No native app has been implemented or validated. All behavior below is planned. Owners: DESIGN owns interaction and visual specifications; IOS owns native implementation; CLINICAL owns health eligibility, quantitative nutrition rules, medication-related guidance and health copy; CONTENT owns licensed/original educational material; QA owns acceptance evidence. LEAD resolves cross-document decisions.

Read with [implementation phases](implementation-plan.md), [agent workflow](agent-workflow.md), [architecture](architecture.md), [data lifecycle and sync](data-and-sync.md), [security and privacy](security-and-privacy.md), [quality gates](quality-and-testing.md), [decisions](decisions.md), [sources](sources.md), the [iOS research synthesis](zero-ios-research.md), and the [91-feature parity inventory](../output/zero-feature-parity.json). The inventory's IDs are stable traceability identifiers. Source entitlement labels describe Zero, not our access model. The [product roadmap](product-roadmap.md) owns the audit's prioritization and R01–R12 acceptance extensions under P0-07/D029; the backlog still owns assignments and work state.

## 1. Product commitment and evidence boundaries

Build an original iPhone app, iOS 18+, in native SwiftUI/Swift 6, with a watchOS 11+ Apple Watch companion and supported iOS extension surfaces. All launch functionality, including equivalents of documented Zero Plus functionality, is free without subscriptions, trials, purchase flows or paywalls. Local guest core tracking, manual food/habits, history and export require no account. Compatible on-device AI can work locally; cloud AI, sync and social require an optional free account plus their separate purpose consents. Account sign-in alone grants none of those consents. Unsupported on-device processing never silently uploads input. Remote model quotas can produce a transparent retry or manual fallback; quotas must not become a hidden paywall.

The baseline is every planned acceptance criterion in the 91-feature inventory. It covers 13 groups, not a complete private catalog of Zero's current implementation. Full parity is a release claim that needs a feature-by-feature audit; a screenshot, a mock implementation or a provider placeholder is not sufficient. Exact Zero algorithms, artwork, editorial material and unpublished challenge catalogs are not to be copied or described as reproduced. Missing external partner access is a documented dependency, not a completed integration. The November refresh adds eight requirements to the retained 83; the 18 separately identified improvements remain distinct from baseline coverage.

The [HTML concept](../output/fasting-ios-concepts.html) demonstrates two visual directions with illustrative data. It is not the app source, a WebView specification, a native prototype or evidence of functional timer, AI, storage or health behavior. Existing HTML QA is evidence only about that HTML. Its sample dates, 11h 42m timer, award counts and three-tab navigation are not canonical product data. This document supersedes that concept's navigation. The concept's inconsistent Steady month subtitle is resolved here: its proposed target is four qualifying weeks, with progress displayed as N of 4.

Beyond baseline parity, the product differentiates through a shared preference model, explainable schedule adaptation, selectable coaching tone, culturally flexible meal logging, constructive return after interruption, and achievements for learning, nourishment and consistency. These are testable product hypotheses, not demonstrated retention or health benefits.

The product promise is to make an appropriate routine easy to follow, adjust and return to. The roadmap deepens existing capabilities through real-life planning, elective non-fasting/maintenance preferences, completed weekly reviews, constructive comeback, understandable explanations, cuisine benchmarking and data status. Batch recipes, voice/label capture, supported import/restore, meal planning/groceries and appointment reports are specified candidate extensions, outside the mandatory launch scope until explicitly promoted. Later translated languages are also a candidate expansion; English launch remains unchanged. All twelve records are specified and implementation not_started. They do not change the 91 baseline plus 18 improvement requirement count or establish clinical approval.

Delivery is iPhone first. A bounded early native build can demonstrate the phone shell and dependable local tracking before later cloud, guidance, social and Watch work. Label each build with its actual coverage; an early phone milestone does not complete the mandatory parity baseline. Improvements stay separately traceable and need not be bundled into the first phone demonstration. Android remains outside this implementation scope.

## 2. Scope and implementation ownership

| Inventory group | Count | Primary phase / owner | Required product surface |
| --- | ---: | --- | --- |
| fasting | 12 | P3 / IOS | Today, plan sheet, fast editor, history and sharing |
| fasting_estimates | 4 | P3 specification; P8 release only after review / IOS + CLINICAL | Optional educational stage detail separated from clock |
| food | 10 | P5 / IOS + BACKEND | Capture, describe, barcode, favorites, review, correction and share |
| protein | 4 | P5 / IOS + CLINICAL | Reviewed targets, original summary, next-meal suggestions |
| habits | 7 | P4 / IOS | Configurable pillars, goals, water, mood, restoration, timeline and daily recap |
| progress | 7 | P6 / IOS | Calendar, metric details, history, trends, optional correlations |
| motivation | 10 | P7 / IOS + BACKEND + DESIGN | Streaks, awards, challenge attempts, optional friends and share |
| notifications | 5 | P3/P4/P8 / IOS | Personal reminder editor, milestone and guidance preferences |
| education | 4 | Editorial starts P0; app P8 / CONTENT + IOS | Reviewed multimedia library, search, bookmarks and offline items |
| ios_integrations | 10 | P4/P9 / IOS + BACKEND | HealthKit, authorized partners, Watch, widgets, intents, controls |
| account_data | 8 | P2 / IOS + BACKEND | Local use, optional authentication, preferences, sync and portability |
| safety | 3 | P0 rules; verified throughout / CLINICAL + IOS | Eligibility, safe stopping and evidence/claim boundaries |
| medication | 7 | P4-06/P4-07 tracking; P8-07 reviewed estimates/guidance / IOS + CLINICAL | Optional Meds destination, private records/history and Explore learning |

The package graph describes integration dependencies. Execution through P10 advances after each phase passes. P0 records provider-access status, clinical-review owners and data contracts. Live capabilities depend on their required approvals. [Execution sequence](phase-execution.md)

Explicit exclusions: copied branding/content; subscriptions or Family Sharing purchase entitlements; a clinical diagnosis service; measured autophagy or fat-burning claims; competition on fasting duration, low calorie intake or rapid weight loss; unlimited background execution promises; a public social feed. Separate household users receive independent private accounts with the same free feature set. No shared household data is assumed.

## 3. Canonical information architecture

The approved provisional app order is Today, Explore, Me, then Meds when enabled by a local Settings choice. Each tab preserves its own navigation stack. Me opens Profile/Settings. Global Add presents the shared logging sheet. D039 leaves current Zero order and insertion to the later O013 parity review.

| Destination | Root and hierarchy | Primary action |
| --- | --- | --- |
| Today | Current fast and selected pillars, daily timeline/recap, meal/protein details and optional weight glance; Plan remains a nested route | Start or End fast; log food/habits from a card or global Add |
| Explore | Topic/search/filter feed containing reviewed learning and challenge catalog/joining; nested Coach/weekly-review enhancements | Read/watch/listen or discover/join a challenge |
| Me | Profile entry, calendar/day, full history, metric charts, streaks, achievement collection and active/completed challenges | Inspect/correct records, inspect an award/challenge or open Settings |
| Meds (conditional) | User-declared courses, dose and symptom records, reminders, medication/weight history and gated estimate detail | Inspect/log a user report; no dose decision |

FoodFeature remains a nested journal/capture/review flow opened from Today or global Add, with no separate Food tab. Full food-history and saved-meal capabilities remain in scope. Explore owns challenge discovery/joining. Active attempts open through Me → Profile → Challenges, and completed attempts through Me → Achievements → Completed Challenges; Explore links to that same Me-owned attempt rather than creating a second history. Me also houses general records and awards; a weight glance on Today links to the same Me metric detail. Medication education is discoverable in Explore and can be linked from Meds.

The Meds tab is absent by default. A downloaded course, AI response, deep link or sign-in cannot enable the local mode. A link targeting hidden Meds offers the explicit Settings/enable route without revealing health content. Disabling mode while Meds is selected returns to Today after resolving any unsaved editor through save/discard/cancel; it cancels future medication reminders but retains history and a private Settings → medication-data route. Cancellation leaves mode and draft unchanged. Re-enabling mode requires an explicit choice and grants no cloud consent or clinical clearance. Reset/logout/identity change clears the active account’s tab stacks and private drafts according to data-and-sync.md; it never exposes another account’s history.

Deep links and shared Add entrypoints preserve the initiating route/draft and return focus when dismissed. Timer End stays reachable on Today; no feed or optional tab blocks it. Build one native navigation/router contract with typed routes for Today, Explore, Me and conditional Meds; do not duplicate state between link hosts.

### Screen register

Every entry requires default, loading if relevant, empty, error, accessibility and dark-appearance specifications before its implementation ticket closes. Existing screen IDs remain stable traceability labels even when their destination changes; their letter prefix does not define a tab. Roadmap screen additions below are prospective: an upgrade extends its existing requirement, while a row marked candidate is not a launch obligation or enabled entrypoint until the roadmap promotion rule is satisfied.

| ID | Screen / presentation | Key contents and exit |
| --- | --- | --- |
| O01 | Welcome | Original value proposition; local use; privacy overview; continue |
| O02 | Eligibility | Reviewed screening and why it matters; non-fasting route |
| O03 | Goals | Optional wellness goals; optional weight goal; no promised date |
| O04 | Routine/preferences | Schedule, typical meal times, diet/cuisine preferences, preferred units |
| O05 | Initial plan | Reviewed conservative choices; rationale; edit/skip |
| O06 | Experience preferences | Calm / Direct / Playful; simple journal / nutrient detail; original accessible styling |
| O07 | Permission education | Separately explain Health, camera and reminders when first useful; do not demand all at once |
| O08 | Optional account | Continue locally or choose supported sign-in; clear sync boundary |
| O09 | First-day confirmation | Today with actual chosen plan and one next action; no fake progress |
| T01 | Today | Idle, planned, active, stopped, completed and non-fasting presentations |
| T02 | Weekly Plan sheet | Days, meal windows, planned breaks, rationale and future changes |
| T03 | Plan editor | Per-day timing, allowed target, effective date, conflict explanation |
| T04 | Active/completed fast editor | Actual timestamps with timezone context; delete/undo path |
| T05 | Fast summary | Actual duration, optional note, neutral goal result, edit and share preview |
| T06 | Pillar/goal editor | Select/reorder goals, units, reviewed target explanation and effective date |
| T07 | Quick habit log | Water amount; mood/note; restoration; appropriate metric fallback |
| T08 | Daily timeline | Source-labeled, deduplicated records and detail routes |
| T09 | Medication settings (Me → Settings) | Explicit opt-in, record visibility, user-entered schedule and private reminder choices |
| T10 | Medication record editor (Meds) | User-reported dose/time with explicit units; correction, deletion and duplicate recovery |
| T11 | Symptom record editor (Meds) | Optional user description and timing; reviewed help route; no inferred drug causation |
| T12 | Daily recap | Selected-pillar summary, coverage/unknown states and routes to underlying records |
| T13 | Temporary circumstances (R01 upgrade) | Declared travel/shift/busy/break windows, expiry and an inspectable accept/edit/decline plan proposal |
| T14 | Return card (R07 upgrade) | Dismissible, appropriate next action or continued break; no required backfill or penalty |
| F01 | Food journal | Day selection, drafts, saved meals and optional totals |
| F02 | Meal capture sheet | Camera/photo selection, available flash control, optional portion/exclusion instructions; source consent; preserved draft |
| F03 | Text/manual meal entry | User description or nutrient/serving input; save draft |
| F04 | Barcode capture/result | Candidate match, serving review, unknown-code fallback |
| F05 | Meal review/detail | Components, portions, estimate provenance, edit, confirm, delete |
| F06 | Correction preview | Original vs proposed component/nutrient changes; accept/cancel/undo |
| F07 | Saved meal editor | Name, components, portions, relog date and template deletion |
| F08 | Daily nutrition detail | Reviewed target rationale, actual totals, original score explanation, optional suggestions |
| F09 | Recipe/batch builder (R02 candidate) | Ingredient/raw-cooked state, supported quantities, declared yield/servings, version review and chosen portion |
| F10 | Voice/label draft (R03 candidate) | Permission/processing explanation, editable transcription or extracted label, uncertain fields and ordinary meal confirmation |
| F11 | Meal plan and groceries (R08 candidate) | Upcoming meals, leftovers and editable ingredient list; planned and eaten records remain separate |
| P01 | Me overview | Profile entry, selected period, honest coverage, key metrics/charts, achievements and active/completed-challenge routes |
| P02 | Calendar/day detail | Goal state plus unknown/not tracked; all recorded days accessible |
| P03 | Metric chart and ledger | Units, sources, period, overlay, accessible equivalent and add/edit |
| P04 | Weight/biometric editor | Optional goal, date/unit, source distinction, valid edit/delete |
| P05 | Achievement collection | Earned, in progress and hidden; dates, filters and exact criteria |
| P06 | Achievement detail | Original art, why earned, next progress, hide and share preview |
| P07 | Challenge catalog/detail (Explore) | Eligibility, rule, dates/timezone, join/leave and progress visibility |
| P08 | Challenge attempt/detail (Me) | Counted actions, excluded reasons, time remaining, friends, completion history; Explore links resolve here |
| P09 | Share preview | Selected data, privacy choices, native share sheet; no automatic sending |
| P10 | Medication history (Meds) | Dated reported records, source distinction and optional separate weight series; inspect/edit route |
| P11 | Medication estimate detail (Meds) | Reviewed model/version, uncertainty and unavailable state; separate from recorded doses |
| G01 | Explore | Combined reviewed-content/challenge-discovery feed, topics/search and saved items; Coach and weekly review are nested enhancements |
| G02 | Coach conversation | Typed context, pending/error/offline state, sources where relevant; user-approved action proposals |
| G03 | Check-in / weekly review | Optional feelings/constraints; observations; one proposed next step |
| G04 | Learn/search | Topic browsing, keyword/media filters, no-results recovery, reviewed metadata |
| G05 | Content player/detail | Article/audio/video, captions/transcript, bookmark, feedback and permitted download |
| G06 | Saved/offline library | Current version, download state, removal and retired-content explanation |
| G07 | Medication learning | Original reviewed material, review/version metadata and suitable professional-help routes |
| G08 | Experiment outcome (R06 upgrade) | Original accepted change, observation coverage, optional reflection and keep/change/stop/skip; further changes require review |
| S01 | Profile | Editable identity and feature-required body/profile inputs |
| S02 | Experience | Layout, tone, units, nutrition detail, haptics and display preferences |
| S03 | Reminders | Day/time/category, quiet hours, timezone behavior and OS status |
| S04 | Connected data | HealthKit categories, partner status, last successful sync and manual routes |
| S05 | Account/sync | Local/connected state, supported sign-in, pending changes and conflict resolution |
| S06 | Data tools | Export, reset data and delete account as separate flows |
| S07 | Eligibility review | Change in circumstances; reviewed non-fasting route; effect on future suggestions |
| S08 | Help/limitations | Model/food uncertainty, wellness boundaries, contact/support route |
| S09 | Sources/content review | Review dates, evidence and original formula descriptions |
| S10 | Accessibility/help preferences | Discoverability of accessible controls and device-setting explanations; no duplicate OS switches |
| S11 | Experience choice (R05 upgrade) | Appropriate fasting, elective non-fasting or maintenance preferences; selected pillars/detail and explicit active-fast/draft resolution |
| S12 | Import/restore preview (R04 candidate) | Separate operation choices, supported format/mapping, duplicates/failures, owner/generation checks and commit/cancel |
| S13 | Report preview (R09 candidate) | Selected dates/categories, source/coverage labels, redaction and deliberate export/share |
| S14 | Why-this detail (R10 upgrade) | Inputs/rule/source/coverage/stale state and authorized correct/forget links; returns to initiating route |
| S15 | Data status (R12 upgrade) | Saved-local, pending/acknowledged sync, source last-success, conflict and useful recovery; existing controls retain their routes |

Watch: W01 status/timer; W02 start/goal; W03 end/summary; W04 edit start; W05 accidental-fast deletion; W06 sync state. Extensions: E01 small/medium Home/Today widget; E02 Lock Screen accessory; E03 complication families; E04 App Intents status/start/end; E05 meal quick-entry control/action. Actual supported families and platform availability are finalized in P0/P9, not assumed from promotional images.

## 4. Onboarding, eligibility and conservative defaults

Sequence O01 → O02 → minimal goals/routine → initial plan if eligible → experience preferences → Today. Accounts, devices, weight, extensive questionnaires and remote AI are not prerequisites to using suitable local tools. Ask each permission at its first relevant action, using a clear pre-permission explanation. Denial does not restart onboarding.

Experience selection explicitly offers suitable non-fasting tools and an optional maintenance goal label even when a user is eligible for fasting. Maintenance is not a calculated energy prescription. The selected experience changes relevant pillars, future prompts and recognition consistently; it preserves history and cannot override eligibility. A later change with an active fast or private draft requires explicit resolution rather than silently fabricating an end or discarding input. See [R05 acceptance](product-roadmap.md#r05-elective-non-fasting-and-maintenance).

A guest can choose a meal or habit as their first action and log a named meal in the simple journal with nutrients left unknown. A person who hides weight keeps an intentional route to their existing measurement ledger in Me. Their Today glance, reminders, Coach prompts and recognition respect that choice. When weight is visible, show what was reported, what was derived and which dates lack observations, with a route to inspect or correct the source. A disrupted week can end with keeping the same routine, editing it, or continuing a break. A change in a trend alone does not trigger a more restrictive plan.

The proposed initial audience is adults. CLINICAL review begins in P0 and must approve the screening policy before live fasting guidance. This includes exact age logic, required questions, sensitive-answer storage, categories and copy for pregnancy/breastfeeding, current/past eating disorder concerns, diabetes/glucose-lowering medication, other food-dependent medication, underweight/malnutrition concerns and relevant conditions. This list is a screening-design input, not a clinical protocol. A qualified human reviewer must approve the actual rules and duration/target bounds before fasting recommendations ship. No agent may invent a numeric safe threshold or mark this review complete.

Use three product states, derived from the approved rules: eligible for general wellness fasting guidance; fasting guidance unavailable pending appropriate professional advice; and unknown/incomplete eligibility. The latter two states keep non-fasting tools available and do not issue a fasting plan, fasting reminders, restriction-focused challenges or zone estimates. Never imply that an in-app checkbox grants medical clearance. Returning users can update circumstances through S07; the same decision must reach plans, Coach, reminders, achievements and Watch.

Symptoms/concerns during a fast always have a direct route to End. There is no confirmation demanding justification, warning about losing a streak, instruction to push through, or compensatory next-day plan. The approved symptom escalation copy is a CLINICAL deliverable. Severe/urgent symptom support must use reviewed language and regional emergency guidance where appropriate. Do not generically recommend electrolytes, medication changes or a longer fast.

Onboarding acceptance: after cancellation/relaunch, resume the last committed step; skipped optional fields remain absent rather than inferred; all defaults are shown; plan rationale is readable; selected units/tone/layout persist; changing eligibility cancels inappropriate future reminders and suggestions without erasing previous history. QA: Q-ONB-01 through Q-ONB-04, Q-SAFE-01 through Q-SAFE-03.

## 5. State inventory and rendering contract

Use explicit view states rather than inferring success from an optimistic screen. An empty HealthKit result is not proof of zero measurements or permission denial. Source/permission details and their platform limits follow the data architecture.

| Domain | States that must be designed and tested | Required behavior |
| --- | --- | --- |
| Global | First use, empty, populated, loading, partial, offline, stale, retryable error, terminal error, locked/protected data unavailable | Keep available actions usable; distinguish a draft from committed data; explain recovery |
| Fasting | No plan, planned, active below target, target reached, over target, ended early, completed, edited, accidental/deleted, conflict | End stays accessible; over-target display does not reward extension; one authoritative active fast |
| Eligibility | Eligible, guidance unavailable, unanswered/unknown, changed circumstances | Show appropriate non-fasting tools and a consistent explanation everywhere |
| Meal | Draft, uploading, analyzing, uncertain result, review required, confirmed, correction pending, corrected, failed, deleted | Never silently discard a draft or treat an estimate as verified; cancel/retry does not double-save |
| Medication | Disabled, enabled with no records, draft, committed, corrected/deleted, reminder scheduled/unavailable, estimate unavailable/stale | Keep user reports distinct from calculations; no automatic fasting clearance or dose advice |
| Data source | Not connected, permission requested, no returned records, limited/denied access, connected, stale, token expired, partner unavailable | Provide manual entry; separate last attempt from last successful import |
| Goals | Not selected, selected/unconfigured, in progress, met, not met, untracked, changed | Unknown differs from zero or failure; historical goals remain interpretable |
| Progress | No records, sparse, full, conflicting, corrected/deleted source, period with no measurements | Do not fill gaps with invented measurements; show coverage and provenance |
| Motivation | Earned, next/in progress, available, ineligible, hidden, corrected underlying history, reset | Explain rule and date; no punitive presentation; deletion semantics visible |
| Challenge | Available, upcoming, joined, progress, ended by user, expired, completed, repeated, sync pending | Retain attempt identity; explain inclusion and exclusion; no health record deleted by leaving |
| Coach/AI | Ready, model unavailable, unsupported device/OS/language/region, downloading, offline, rate-limited, generation failed, unsafe request, stale context | Keep manual and reviewed content usable; no fabricated successful action |
| Content | Available, downloaded, download queued/failed, updated, retired, unsupported format | Show current review version; keep removal and transcript/caption controls |
| Account | Local, signed in, signing in, recovery needed, sync queued, conflict, export pending/failed/complete, reset pending, deletion pending/complete | Acknowledge persistence and recovery truthfully; enforce lifecycle rules |
| Apple surfaces | Supported, unsupported version/family, not installed, phone unreachable, stale snapshot, protected data unavailable | Show timestamp/state when needed; deep-link correctly; never fabricate current health data |

A screen snapshot is not enough to prove a flow. Its states, events and acceptance evidence must be included in the owning ticket and linked to a QA case.

## 6. Original design system starter

Closely follow the documented Zero screen hierarchy, common entry points and sheet/detail organization using original styling, graphics and content. Quiet focus and Guided day remain earlier exploratory concepts; neither is the frozen native baseline or an obligation to build two layouts. P0-06 validates the source-aligned hierarchy, accessibility and any later optional presentation choice without changing records or available actions.

### Semantic starter tokens

The following are proposals derived from the original concept, not measured accessible palettes. DESIGN must test every actual foreground/background pair and adjust before freezing the token set. Do not copy arbitrary HTML pixel sizes into SwiftUI.

| Token | Light | Dark | Usage |
| --- | --- | --- | --- |
| background | #F4F5EE | #14201A | Page background |
| surface | #FFFFFF | #1F2D25 | Cards/sheets with appropriate native material hierarchy |
| textPrimary | #213C2D | #EDF3E9 | Primary content |
| textSecondary | #596B5F | #B3C3B5 | Secondary content, subject to contrast checks |
| separator | #DCE4D8 | #3A4A3D | Nonessential boundaries |
| accent | #285B40 | #C6E2AB | Primary actions and selected state |
| onAccent | #FFFFFF | #19321F | Text on accent |
| accentSubtle | #E5EDDB | #2C432E | Selected supportive backgrounds |
| awardBronze | #9C592D | #E4A777 | Decorative achievement detail |
| awardGold | #F4D492 | #8C6836 | Decorative material; never sole information carrier |
| awardSurface | #FFF1CE | #513E24 | Achievement treatment |

Spacing scale: 4, 8, 12, 16, 24, 32 points. Proposed card radius 20; primary-action radius 16; sheet shapes use native conventions. Use semantic typography with Dynamic Type: title/title2, headline, body, callout, caption. Body defaults to the system's body style, not the concept's dense 11–14 px copy. Timer uses scalable monospaced digits with units announced explicitly. At accessibility sizes, replace a fixed ring composition with a stacked readable layout. Do not truncate critical timestamps or End.

Use native navigation, sheets, share sheets, date/number pickers and system symbols where suitable. Original badge art has a documented license/source and vector masters. Art must remain legible at collection size and cannot encode the criterion only through its picture. Name and rule accompany every award. Full-screen confetti is optional and never blocks ending/logging. Brand/name decisions remain open in decisions.md; avoid building Zero's visual identity into assets or identifiers.

### Accessibility and interaction acceptance

Our proposed implementation standard is at least 44 × 44 pt hit regions for primary and frequent controls with sufficient separation. Support all Dynamic Type sizes, VoiceOver, Voice Control, Switch Control, Bold Text, Increase Contrast, Differentiate Without Color and Reduce Motion. No essential state uses color, haptics, animation or sound alone. Date/units/values are localized; all strings use the localization system even while content is English first. See Apple's [button guidance](https://developer.apple.com/design/human-interface-guidelines/buttons), [accessibility guidance](https://developer.apple.com/design/human-interface-guidelines/accessibility) and [chart guidance](https://developer.apple.com/design/human-interface-guidelines/charts). These are platform design guidance, not evidence our implementation complies.

VoiceOver should announce a timer as a concise duration and state, not every second. Calendar entries describe date, selected pillar, value and tracked/unknown/completed state. Charts include a high-level factual summary, units, period, point exploration and an accessible ledger. A drag or color legend cannot be the only route to data. Focus returns to the initiating control after sheets dismiss, and moves predictably to the result after a significant save.

Motion proposal: 120–180 ms pressed/selection feedback; 200–300 ms small state transitions; an optional award reveal no longer than 700 ms. Respect interruption and reduced-motion preferences. Do not animate the main timer ring continuously or pulse urgent scarcity cues. Haptics are brief, consistent, optional and complement visual feedback. The exact timings are design targets for prototype testing, not Apple requirements. Apple's [motion](https://developer.apple.com/design/human-interface-guidelines/motion) and [haptic](https://developer.apple.com/design/human-interface-guidelines/playing-haptics) guidance supports purposeful, optional feedback.

## 7. Canonical user flows and acceptance

The inventory acceptance criteria remain mandatory. The flows below add interaction details and name required evidence in quality-and-testing.md. Changes to these flows require a decision entry, not a silent implementation shortcut.

### U01 — Plan, start, finish and correct a fast

1. Eligible user opens Today → weekly plan → chooses a reviewed preset or saved custom preset.
2. Show target duration, planned local end and actual start behavior. Saving a plan does not falsely start a fast. A plan change records its effective date.
3. Start once from Today or Add; persist before presenting a committed active state. Double taps/retries return the existing active fast.
4. Switch elapsed/remaining and expanded/compact; settings persist. Changing the goal recalculates planned end without changing actual start.
5. End at any time, including early. Save one end event and show actual result; note/share are optional. The recent-completion surface expires after 15 minutes consistently in app, Watch and widgets; the underlying completed fast and its historical summary remain available in history.
6. Edit actual start/end, add a missed past fast, or delete an accidental record. Explain overlaps, future end and end-before-start in place. Offer correction, not silent clipping.
7. History, calendar, challenge progress, achievements, reminders, widgets and Watch use the same committed interpretation. Cancel obsolete notifications.

Acceptance: record identity survives edits; no second active fast; timer depends on authoritative timestamps rather than accumulated UI ticks; ambiguous daylight-saving times have an explicit offset choice; unknown clock changes are handled visibly; sharing shows a preview. QA Q-TIM-01–10, Q-EDIT-01–04, Q-NOT-01–03.

### U02 — Customize routine and apply an adaptation

Today → Plan → edit particular days or planned breaks. Keep the original version for historical interpretation. Weekly review may propose a schedule adjustment with reason, inputs, before/after and effective date. Accept, edit and decline are equally clear. Decline persists for that proposal and is not repeatedly nagged. Never autonomously extend duration, move the user's records or override a clinical constraint. Travel/shift preferences are explicit; no calendar access is presumed. QA Q-PLAN-01–03, Q-COACH-01.

T13 makes existing structured temporary circumstances discoverable: choose windows/dates, inspect expiry or “until I change it,” then review the proposal. Shared context, planner, reminders and Coach must use the same effective interpretation. Stale proposals request refresh/review and no-data states do not invent a routine. [R01](product-roadmap.md#r01-real-life-planner) supplies the acceptance extension; canonical context/plan models remain in data-and-sync.md.

### U03 — Log, review and correct food

Today food card/global Add/deep link → choose Photo, Describe, Barcode, Saved or Manual → capture input → preserve draft → analyze or look up where supported → review components, portions and estimates → confirm once. Recognition does not automatically commit a meal. Photo feedback asks about hidden oil/sauce and uncertain serving size when relevant; do not invent a precise confidence percentage unsupported by the model.

Capture also accepts optional typed context alongside a photo, including quantities and pictured items the user did not eat. The review must preserve those exclusions and expose uncertain interpretation for correction. Expose flash only where the device supports it and preserve a manual route if the camera is unavailable. Quick Picks consider both recency and repeated use through an independently specified ranking; suggestions retain the user's accepted component/portion corrections.

Unknown barcode, unreadable label, unavailable model or network failure routes to manual/text entry without losing existing input. Meal detail permits component/serving edits, manual nutrient edits and a natural-language correction. Correction produces a reviewable diff, accepts once and has an undo path. Reject negative/impossible units and malformed model output at the boundary. Deleting/editing a meal updates totals and derived feedback once. Save as a reusable meal template; relogging creates a new dated meal rather than mutating the template. Sharing is previewed with nutrient/goal visibility choices. QA Q-FOOD-01–08, Q-AI-01–08.

Simple-journal mode hides distracting numeric summaries, while nutrient detail stays available on request. No food is labeled morally good/bad; do not infer allergies are absent or a photographed meal is safe for a condition. Cuisine preferences improve suggestions without inferring ethnicity, religion or diagnosis.

The candidate F09/F10/F11 journeys extend this same nested food flow only after promotion: build a batch recipe and choose a portion ([R02](product-roadmap.md#r02-batch-recipes-and-portions)); convert voice/label input to a reviewable draft ([R03](product-roadmap.md#r03-voice-and-nutrition-label-capture)); plan meals and edit groceries without counting them as eaten ([R08](product-roadmap.md#r08-meal-planning-and-groceries)). They do not replace or block existing manual/text/photo/barcode entry. Supported cuisine and correction benchmarks are already required by [R11](product-roadmap.md#r11-regional-food-benchmarks-and-later-languages); translated languages remain separate future scope.

### U04 — Protein, hydration and selected habits

Choose visible pillars; unselected pillars do not reduce progress. A reviewed target explanation identifies inputs and limitations. User changes show units, bounds and effective date; historical days use their applicable goal version. Weight/height or other body inputs are requested only where the chosen feature needs them. CLINICAL must approve formulas and condition handling before automatic targets ship.

Water quick add supports units, custom quantities, correction and accidental duplicate undo. Do not encourage drinking beyond the approved goal to gain reward points. Mood/note/restoration are optional and private by default. Manual entries remain distinct from external source records. QA Q-HAB-01–04, Q-PROT-01–03.

The daily recap (`habits.daily_recap`) summarizes only selected pillars against the goal versions applicable to that date, with an accessible textual equivalent. Each value links to its records; partial coverage, untracked goals and unknown data remain explicit. Correcting a source record refreshes the recap once. A planned break or safe stop follows the same interpretation as Today and Me, without creating an artificial failure or fabricated activity.

### U05 — Connect data, inspect history and understand trends

Settings → Connected data → choose specific categories → native authorization → source-labeled import/status. A user can decline/revoke access and continue manual entry. Repeating import is idempotent. Timeline displays reconciled entries with provenance; it does not double count Watch and phone activity. Source deletion/correction flows through derived views according to data-and-sync.md.

Me → date/period → metric/chart/ledger → underlying entries → permitted edit/add. Display missing as unknown, not zero. Users can reorder/hide charts and toggle fasting overlays without deleting data. Correlation explanations state that observed association is not causation and do not prescribe treatment. Weight goals are optional and removable. QA Q-HEALTH-01–06, Q-PROG-01–04.

### U06 — Earn and explore achievements

A committed qualifying event updates progress deterministically. A small inline message is the default; eligible users may opt into a brief richer reveal. Open Me → Achievements → award → exact criterion, date and supporting accomplishment. Show the next meaningful step, not a page of discouraging locks. Awards do not disappear because a streak ends. Hiding an award does not erase history. Reset/delete behavior is explicitly disclosed and follows the lifecycle contract. QA Q-AWARD-01–05.

### U07 — Join, repeat, leave and share challenges

Explore → Challenges → inspect rules/eligibility/timezone/counting start → join → optionally select sharing visibility → log qualifying actions. Inspect the accepted attempt through Me → Profile → Challenges and completed attempts through Me → Achievements → Completed Challenges. Explore shortcuts resolve to that same attempt ID and Me route. Active attempts show count, time remaining and a neutral recovery route. Leaving does not delete health records. Repeating a rolling challenge creates a new attempt and retains prior completed attempts. Multiple attempts cannot double-award the same completion. Invitation links validate current availability/eligibility, then request a free account and separate social consent. Friends see only the challenge summary selected for sharing; withdrawal stops future visibility. Personal local challenges do not require an account. Sharing always has preview and native share sheet. QA Q-CHAL-01–06.

### U08 — Check in, learn and receive coaching

Explore → optional check-in → typed preferences and appropriate recent context → useful observation with coverage limits → at most one proposed action → accept/edit/decline. Coach cannot silently update plans, log meals, change targets or send messages. All suggested actions route to ordinary validated commands. Weight-focused prompts are suppressed when unsuitable or disabled. New constraints must affect reminders and plans, not only the text reply.

An accepted weekly experiment returns to G08 for an optional completed review: original choice, observation interval/coverage, user reflection and keep/change/stop/skip. A new change still requires explicit validated acceptance. Skipped reflection remains unknown and observed association is not a causal result. [R06](product-roadmap.md#r06-completed-weekly-experiment-reviews) extends weekly-review acceptance. A return after interruption offers one dismissible appropriate next step or continued break through T14; no compulsory backfill, inferred failure or extra restriction is permitted under [R07](product-roadmap.md#r07-constructive-comeback).

Learn offers original/licensed articles, audio and video with named reviewer, reviewed date, sources, captions/transcripts, search, bookmarks and selected offline downloads. Feedback changes recommendations transparently. Retired/revised content is identified, and stale medical claims are not kept as current guidance. QA Q-COACH-01–05, Q-CONTENT-01–03.

Learn also offers topic-led discovery into the same reviewed library. Topic selection and feed order cannot bypass age/eligibility/content restrictions or introduce unreviewed medical claims. Empty topics, retired items and unavailable downloads have the same recovery behavior as search results.

### U09 — Configure reminders and Apple surfaces

Settings → Reminders separates personal schedule, milestone, nutrition, check-in/challenge/weight, estimated education, news and content categories. Each can be disabled. Quiet hours and timezone behavior are explained. OS permission status is distinct from in-app preference. Ending/editing fasts and completing logs cancels redundant work. Do not promise exact OS delivery time. Refusal of marketing does not disable personal reminders.

Watch and widgets use the same fast identity/status. Lock-screen notifications are generic by default; exact fasting/timer displays on shared surfaces require a separate explicit opt-in and follow the privacy contract. Siri start/end/status has clear duplicate/no-active responses. Meal actions from supported Lock Screen, Control Center, app shortcut or Action button open a reviewable draft; they never upload private content or record an analysis without the required flow. Unsupported OS/device surfaces retain an in-app route. QA Q-NOT-01–04, Q-APPLE-01–07.

### U10 — Local use, optional sync, export, reset and delete

Start locally; optional sign-in offers supported identity methods without a subscription. Merge/restore decisions preview the actual conflict where appropriate; no blind account overwrite. Offline edits remain visible as pending and survive restart. Reconnection reconciles one active fast, sources and deletions using data-and-sync.md.

Export includes documented machine-readable dates/timezones/units and selected history, goals, profile and awards without payment. Reset accrued data and account deletion are different actions with exact scope, confirmation, export offer and completion/failure states. App deletion does not claim to delete external HealthKit/partner records. A delete request that cannot finish offline remains clearly pending; stale devices must not resurrect erased records. Household members remain separate private profiles. QA Q-DATA-01–08, Q-SYNC-01–06.

S15 provides a coherent [data-status view](product-roadmap.md#r12-data-status-screen) over these existing contracts: a durable local save is distinct from queued work, server acknowledgement and the last successful partner import. Recovery controls use existing authorization/idempotency; a network connection alone never means “synced.” S12 [supported import/restore](product-roadmap.md#r04-supported-history-import-and-local-restore) and S13 [appointment report](product-roadmap.md#r09-appointment-ready-report) are candidate journeys, not implied capabilities of the current export requirement. Restore does not restore cloud consent or bypass deletion fences; a report preview controls selected fields and never automatically sends them.

### U11 — Optional medication records and reviewed context

This is our independent interaction contract for `medication.mode`, `medication.dose_log`, `medication.reminders`, `medication.side_effects`, `medication.history_weight`, `medication.level_estimate` and `medication.education`. Its canonical persistence, authorization and lifecycle behavior belongs in data-and-sync.md and security-and-privacy.md; it does not authorize a separate medical advice service.

1. Medication mode begins disabled. Choosing it in Me → Settings enables the optional Meds tab and explains the recordkeeping purpose, private display choices and available limitations. Turning it on does not grant fasting eligibility, authorize cloud processing or require an account for local records.
2. A user can record what they report taking with an explicit quantity/unit and actual date/time, then inspect, correct or remove the record. Saving/retrying one action must not create duplicate records. Input validation never invents a prescription or converts an unknown quantity into zero.
3. A reminder reflects an explicitly entered schedule. Permission denial, quiet hours, time-zone changes and unavailable scheduling are visible. No recorded action means the app lacks a report; it cannot infer that a dose was missed, advise a catch-up dose or adjust the next dose.
4. Optional symptom entries retain the user's description and timing. Display a suitable reviewed help route; temporal proximity is not a finding that a medicine caused the symptom. The app does not diagnose severity or reassure someone to continue a concerning regimen through model-generated copy.
5. Meds shows dated user reports and an optional, separately labeled weight series. Edits, source distinctions and missing observations remain visible. The app does not attribute a weight change to drug efficacy or reward escalating dosage or weight-loss speed.
6. An estimated-level surface stays unavailable until O015 approves the exact model, supported inputs, limitations, regulatory position and validation evidence. Unknown drug/formulation, insufficient history, unsupported units or stale inputs produce a reasoned unavailable state. Do not invent a half-life or label a calculation as a measured concentration, therapeutic threshold or instruction to take medication.
7. Explore provides original, versioned and appropriately reviewed learning. Neither Coach nor educational links can prescribe, change dosage, interpret a missed dose or promise treatment effects. Personalization and any external processing obey separate purpose consent and the shared context contract.

Disabling the mode hides its optional surfaces and cancels its future reminders without silently deleting history. Record erasure, export, reset, account deletion and device replacement retain their distinct canonical flows. Medication/symptom detail stays out of default notification previews, public shares, diagnostic logs and general achievement rules. P4-06 implements local tracking, P4-07 verifies its failure cases, and P8-07 owns reviewed estimation/guidance. QA Q-MED-01 through Q-MED-08 cover these flows. Qualified review under O015 and the applicable privacy gates remain necessary before the affected real-user capability can be enabled; synthetic fixture work can proceed.

## 8. Achievement and challenge rules proposed for v1

These are original proposed product rules, not Zero's ladder. P0/P7 DESIGN, CLINICAL and QA must review the catalog before it is frozen. No achievement requires progressively longer fasting, extra exercise through symptoms, target overconsumption, lower calories or faster weight loss. Chosen non-fasting plans can earn the general participation collections.

| Stable rule ID | Award | Proposed exact criterion |
| --- | --- | --- |
| award.first_checkin.v1 | First step | Save one optional check-in; one award per profile |
| award.first_chapter.v1 | First chapter | At least one selected habit/check-in on 10 distinct plan-local dates; at most one credited date per day |
| award.welcome_back.v1 | Welcome back | After at least seven plan-local dates without a qualifying activity, save a next-step choice or suitable check-in; one lifetime award, return count can increase |
| award.meal_rhythm.v1 | Meal rhythm | Create three distinct saved-meal templates; repeated save/retry of one template counts once |
| award.curious_mind.v1 | Curious mind | Complete five distinct reviewed lessons with an explicit completion action; no time-on-screen surveillance criterion |
| award.steady_month.v1 | Steady month | Complete four qualifying planned weeks; a qualifying week satisfies the user's precommitted weekly participation target; planned breaks and safe stopping count as following an appropriate plan |
| award.own_pace.v1 | Your own pace | Complete three distinct weekly reviews; choosing to keep the current plan is a valid decision |

A weekly participation target is frozen for that week's interpretation. Future edits may change future targets; retroactive goal lowering cannot silently manufacture a completed challenge. Define special cases during the clinical/product review, particularly changing eligibility mid-week. Choosing safe stopping is never a negative event. Do not award an immediate badge for repeated starting/stopping of artificial fasts.

Maintain two separately labeled measures under D019. First, the documented gap-based fasting streak shows current and longest sequences with less than 24 hours between successive eligible logged fasts. The source describes the gap threshold but leaves endpoint/qualifying-record interpretation insufficiently precise for edge cases; P0/P3 must freeze the exact endpoint, eligibility and equality fixtures in architecture.md/data-and-sync.md before implementation. The proposed endpoint interpretation is prior end to next start, pending that evidence freeze. Planned rest does not falsely preserve or increment this historical gap streak. An early stop remains a valid saved record and receives no punishment or prompt to continue fasting or eat/start merely to retain the count. Users can disable its presentation.

Second, weekly consistency measures following the chosen schedule, including planned breaks and safe stopping, independently of the gap streak. A planned rest date neither adds an artificial fast nor counts as failure. Weekly targets are versioned, and a missed planned date has a constructive return path. Display the two names, rules and counts separately; never describe weekly consistency as the documented gap-based streak. Exact schedule-date assignment and correction examples are frozen in P0/P3 with DST/travel fixtures. Earned awards and longest historical records remain subject to the integrity and erasure rules below.

Award integrity: rule version, award ID/date and necessary supporting references must be reproducible and idempotent. Awarded status normally persists after later corrections, while current charts/progress recompute; show that source data was changed if relevant. Privacy deletion removes supporting sensitive data according to security-and-privacy.md and data-and-sync.md. Retention does not mean an exemption from erasure. Full reset/account deletion removes the award collection. All source-event and rule-version behavior must be explicit in the schema and tests.

Challenge templates: (a) timed community event, (b) rolling personal challenge, (c) repeating personal attempt, and (d) optional cooperative friend challenge. Every template specifies version, eligible audience, actions, minimum/maximum credit per day, start/end semantics, goal count, exclusion rules, personal data visibility, content reviewer and retirement rule. Use inclusive start/exclusive end instants. Personal-day challenges freeze the attempt's IANA timezone at join and display it; travel does not silently move the deadline. New qualifying records after join count; backfills/edits need the declared event-time and membership rule. The proposed rule is activity occurrence after join, not upload time; its exact boundary behavior is covered in Q-CHAL-02. All count rules remain deterministic offline and after deduplication.

Initial challenge copy should emphasize check-ins, meal-planning convenience, appropriate movement, restoration and learning. Exact nutritional or movement thresholds require the same clinical review as ordinary goals. No leaderboards ranked by body weight, fasting hours or calorie deficit. Friend lists and cheering are optional; notifications cannot reveal sensitive details on a locked device by default.

## 9. Personalization and Coach boundaries

Use explicit typed preferences: selected goals/pillars, schedule, planned breaks, units, display detail, dietary preferences, user-described cuisines/foods, motivation tone, notification windows and approved temporary constraints. Store source, last-confirmed date and scope for remembered preferences. Users can inspect, edit or forget them. Do not infer diagnoses, pregnancy, ethnicity or eating-disorder history from meal photos, body measurements or silence.

Calm: gentle, concise permission to adapt. Direct: short actionable next step without pressure. Playful: optional light celebration without guilt or insults. Example after an early stop: Calm, “Saved. Your plan can adapt to today.” Direct, “Fast saved. Choose what fits your next day.” Playful, “A new chapter saved. Ready when you are.” These are drafting examples awaiting copy review, not clinical symptom messages.

Preferences and constraints are shared across Coach, planner, suggestions and reminders. A user who disables weight tracking must not be asked to weigh by a generic Coach template. A recovery constraint must remove inappropriate movement/weight pressure in every channel. When data are sparse, ask an optional clarifying question or give general reviewed information; do not invent personalized certainty. Observed patterns use neutral language and sample/coverage context.

Use one accessible [why-this explanation pattern](product-roadmap.md#r10-why-this-explanations) across relevant estimates, goals, awards, insights and proposals. Show source/rule version, relevant inputs, assumptions, coverage and stale state with authorized correct/forget links. This is inspectable provenance and reviewed rationale, not a model's hidden reasoning. It must remain useful without a cloud conversation and must not reveal hidden medication details or privileged prompts.

AI writes explanations and proposed changes within reviewed constraints. Deterministic domain rules own eligibility, targets, validation, saved records, award counting and command authorization. AI cannot approve medical eligibility, alter medication, diagnose, claim measured biological state, autonomously increase fasting, or promise results. Model-unavailable/unsupported devices keep deterministic features, manual meal entry and reviewed learning functional. Apple Intelligence is an optional capability, not an iOS 18 device requirement. Offer a clearly labeled cloud route only after a free account and separate relevant purpose consents; never silently switch processing location. External processing and permissions follow the architecture/security contracts; this document does not define a separate upload policy.

## 10. Design and product handoff by phase

| Phase | Required DESIGN / CLINICAL / CONTENT handoff | Acceptance owner |
| --- | --- | --- |
| P0 | Reviewed IA; eligibility/target/estimate review plan with named reviewers and later approval gates; source audit, original-content plan, partner limitations and decision ledger | LEAD + CLINICAL |
| P1 | Native prototype for the source-aligned base and optional-Meds navigation; token/typography library; screen/state register; accessibility annotations; usability findings | DESIGN + QA |
| P2 | Local/account/merge/export/reset/delete flows with exact scopes and failure states | DESIGN + SECURITY + QA |
| P3 | Timer, plan, edits, safe stopping, timestamp/date semantics, reminders and stale/conflict states | IOS + CLINICAL + QA |
| P4 | Pillar/goal and recap rules, unit controls, HealthKit permission/unknown states, source deduplication explanations and private medication-record/reminder flows | IOS + CLINICAL + QA |
| P5 | All meal entry/correction modes, target explanations, score formula copy, uncertainty and unsupported-model states | DESIGN + CLINICAL + QA |
| P6 | Charts/ledgers, missing-data semantics, observed-association copy and accessible summaries | DESIGN + CLINICAL + QA |
| P7 | Original asset catalog, versioned award/challenge criteria, sharing/visibility and lifecycle behavior | DESIGN + CLINICAL + QA |
| P8 | Typed preference/memory controls, Coach boundaries, proposal previews, reviewed multimedia/content metadata and O015-gated medication estimate/guidance states | CONTENT + CLINICAL + QA |
| P9 | Watch/extension family specs, privacy displays, background/stale/unsupported states and device evidence | IOS + QA |
| P10 | Full 91-feature baseline and separate improvement evidence audit, original-asset/license audit, a11y/usability findings closed, claim approval | LEAD + QA + CLINICAL |

For every screen handoff include: state model; exact copy with localization keys; controls and access labels; focus behavior; keyboard/date/unit validation; mock fixtures without real health data; error recovery; analytics events permitted by the security policy; and linked acceptance cases. IOS must not substitute a demo-only success state for a missing service. QA must identify native evidence separately from concept evidence. Any unresolved blocking product/clinical decision is recorded in decisions.md and the phase status, with owner and dependency.

Design validation proposal: before committing the visual direction, run moderated task testing with at least six target users spanning beginner/returning, low-tracking-preference and irregular-schedule needs. Include accessibility users or a specialist review. Tasks: end a fast early, correct a missed start, log/correct a familiar meal, find why an award was earned, and return after a break. Record task completion, time, errors, trust concerns and preference reasons. These are research targets, not results. See the objective release gates and scenario checklist in [quality-and-testing.md](quality-and-testing.md).

After reliable local flows exist, add the roadmap's consented multiweek usefulness study, with audience, baseline, duration and review rules fixed before measurement. Evaluate routine fit, meal correction effort, notification burden, estimate comprehension and returning without pressure, including elected non-fasting activities. Missing responses remain unknown. Retention and self-reported usefulness do not establish health effectiveness. Use the approved research/privacy process; do not add health-content analytics or use fasting hours, weight-loss speed or app time as the product success target.
