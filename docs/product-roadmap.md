# Product roadmap and audit recommendations

Date: November 14, 2026. Owner: LEAD with DESIGN, IOS, BACKEND, QA, CONTENT, SECURITY and CLINICAL for their stated domains. This is the canonical user-behavior and acceptance extension for the product audit under P0-07 and D029. It describes future behavior. No native application, backend feature, clinical approval or user-research result is established here.

Read with [product and design](product-and-design.md), [decisions](decisions.md), [implementation plan](implementation-plan.md), [backlog](backlog.json), [architecture](architecture.md), [data contracts](data-and-sync.md), [privacy controls](security-and-privacy.md) and [quality plan](quality-and-testing.md). The backlog owns priority/classification/dependency metadata and work-package state; this document owns the twelve behavioral definitions and their stable acceptance IDs. The summary table mirrors that selection metadata; broader contextual dependencies in a behavior section do not assign additional packages or requirements. Do not treat its roadmap IDs as additions to the existing 91 baseline plus 18 improvement requirements.

## Product promise and priorities

Build a free, private fasting and food app that makes an appropriate routine easy to follow, adjust and return to. Its strongest opportunities are dependable local tracking, familiar-food convenience, useful adjustments to real-life schedules, and understandable records. Fasting duration, weight-loss speed and time spent in the app are not success measures.

The existing scope already includes photo/text/barcode meals, saved-meal corrections, weekly adaptation, inspectable shared context, a constructive comeback, optional nutrition detail, notification budgets, accessibility, private accounts, learning and Apple surfaces. The upgrades below deepen those promises. Candidate extensions specify additional workflows without silently increasing the mandatory launch barrier.

The [November 29 delivery checkpoints](implementation-plan.md#product-evidence-by-phase) prioritize the experience that connects these upgrades. Start as a guest, log a familiar meal offline, understand optional progress, and return to a useful routine after a missed week. Use the [task comparison protocol](quality-and-testing.md#task-level-comparison-with-zero) to measure whether that experience is easier for its intended users. Use the existing roadmap and promotion rules for additional features.

| Order | Development checkpoint | Product focus and evidence |
| --- | --- | --- |
| 1 | P0 preparation and P1–P3 bounded phone build | Resolve canonical contracts and current navigation evidence; demonstrate local start/end, correction, safe stopping and data status. Assess first-use effort and recovery from errors. D030 permits local evidence before later cross-device verification, without closing the parent package. |
| 2 | P4–P6 tracking checkpoint | Make familiar meals and source-labeled history practical. Benchmark actual target cuisines and corrections. Prototype R02/R03/R04 candidates before committing implementation scope. |
| 3 | P7–P8 experience checkpoint | Integrate real-life planning, elective non-fasting tools, comeback and completed weekly reviews. Run a consented multiweek usefulness study. Prototype R08/R09 only after record/plan contracts are stable. |
| 4 | P9–P10 ecosystem and release checkpoints | Verify consistency on Watch/widgets, full mandatory requirements, privacy, operating costs, clinical/content gates and device evidence. Candidate research does not replace any existing release criterion. |

Early phone builds and TestFlight studies must state their actual coverage. Current HTML concepts and HTML QA remain historical evidence; they depict the superseded Today/Food/Achievements navigation. P0-06 still needs the remaining simulator accessibility and moderated task results for the provisional native routes. D039 assigns exact competitor order and Meds placement evidence to later parity review. This roadmap keeps Today, Explore and Me with optional Settings-enabled Meds, and introduces no additional base tab.

## Classification and promotion rules

Every record below has backlog `state: specified` and `implementation_state: not_started`. Specified means behavior and acceptance are written; it does not mean contracts have passed P0 review or implementation is ready. Unresolved gates O001–O015 retain their existing effect.

- **Upgrade:** deepens an existing requirement. Its owning packages and QA cases must incorporate the linked Rxx acceptance before implementation closes. Contract and clinical/privacy reviews still apply. It does not create a second model, consent system or source of work state.
- **Candidate extension:** a concrete proposal outside the mandatory launch scope. It has no live entrypoint until promoted, implemented and verified. Promote only through a recorded decision, an explicit requirement/package assignment, reviewed contracts and data flows, a bounded user benefit/cost assessment, and updated QA/release dependencies. User authorization for this documentation is not evidence of clinical review or production readiness.
- **R11 scope split:** classify R11 as an upgrade because its cuisine benchmark is already required by O006. Its later-translation component remains a candidate expansion and does not add a launch language. English launch under D024 remains unchanged. There are seven upgrade records and five candidate-extension records.

All additions remain free. Local functions retain an account-free route; cloud processing, synchronization and private sharing use the existing optional identity and separate purpose consents. Candidate capture/import/report data is sensitive. No feature adds advertising, paid access, public social feeds, automatic external sending or automatic physiological/dose decisions.

| ID | Capability | Classification | Priority | Existing requirements affected |
| --- | --- | --- | --- | --- |
| R01 | Real-life planner | Upgrade | First | enh.adaptive_week, enh.shared_context, enh.notification_budget |
| R02 | Batch recipes and portions | Candidate extension | First | food.saved_meals, food.components, enh.meal_memory |
| R03 | Voice and nutrition-label capture | Candidate extension | Next | food.text, food.photo, food.manual_nutrient_edit |
| R04 | Supported history import and local restore | Candidate extension | First | account.export, enh.local_guest, fasting.backfill |
| R05 | Elective non-fasting and maintenance | Upgrade | First | enh.tracking_modes, enh.shared_context, enh.weekly_consistency, safety.eligibility |
| R06 | Completed weekly experiment reviews | Upgrade | Next | enh.weekly_review, enh.shared_context |
| R07 | Constructive comeback | Upgrade | First | enh.comeback, enh.weekly_consistency, enh.notification_budget |
| R08 | Meal planning and groceries | Candidate extension | Later | food.saved_meals, enh.meal_memory |
| R09 | Appointment-ready report | Candidate extension | Later | account.export, progress.biometric_trends, medication.history_weight, medication.side_effects |
| R10 | Why-this explanations | Upgrade | Next | enh.estimate_uncertainty, enh.weekly_review, progress.correlation_charts |
| R11 | Regional-food benchmarks and later languages | Upgrade; translations candidate | Next | food.text, food.photo, enh.meal_memory, account.language_preferences |
| R12 | Data-status screen | Upgrade | First | enh.privacy_center, account.cloud_sync, account.export, integration.resync_deduplicate |

## Common acceptance and research rules

Each implementation brief links the relevant Rxx-Ax IDs, existing requirement IDs, actual package owner, contract revision and QA scenario. Verify important failure cases with synthetic fixtures; later native/device evidence and qualified approval remain distinct. Successful prototype tasks cannot verify persistence, security, clinical effectiveness or production capacity.

Before an implementation study, specify its audience, tasks, baseline, planned duration and review rule in the quality plan. Add a consented multiweek diary/beta study after reliable local flows exist: include beginners, returning users, irregular schedules and people preferring minimal tracking. Measure effort to log/correct a familiar meal, notification usefulness/burden, ability to return after interruption, trust in estimates, and whether a proposed change was useful. Include chosen non-fasting activities and self-reported routine usefulness; a missing response is unknown. Fasting hours, weight change and clinical outcomes are not substitutes for these measures. Self-report and observed retention are not proof of health benefit.

Use moderated tasks and optional research rather than adding sensitive analytics by default. Any telemetry must stay within the approved diagnostic/event allowlist and consent rules; do not send meal descriptions, values, journal text, symptom reports or AI prompts. Establish numeric product-study targets before the study after an observed baseline; this roadmap does not invent passing results or universal health thresholds. The quality plan owns the study protocol and evidence.

## R01 Real-life planner

**Classification/state:** upgrade; specified; implementation not_started. **Owner:** DESIGN + IOS; CLINICAL reviews permitted adaptations. **Dependencies:** P3-01, P8-01/P8-02/P8-06, O002/O003 as applicable; canonical shared context, plan and reminder contracts. **Entry:** Today → Plan → temporary circumstances, with the same proposal reachable from Explore → weekly review.

**Problem/example:** a rotating-shift worker or traveler should not repeatedly reconfigure separate reminders and coaching preferences. Choose a declared circumstance such as travel, shift work, a busy period or taking a planned break; choose its dates/windows and review the resulting schedule. No calendar/device inference is assumed. Illness/recovery only suppresses or simplifies guidance under reviewed policy.

**Behavior and states:** display current and proposed future windows, reason, inputs, effective date and expiry. Accept, edit and decline are equally available. A stale context/plan produces a refresh-and-review state; cancel preserves the current plan and draft. An open-ended constraint requires a visible “until I change it” choice. Save locally before presenting it as committed; cloud availability cannot block an eligible local edit. Use the shared context service and domain policy, not a separate planner copy. Private circumstance details stay out of notifications and logs.

| Acceptance ID | Required evidence / behavior |
| --- | --- |
| R01-A1 | selecting, editing or removing a temporary constraint produces one inspectable proposal tied to current plan/context revisions; past records and targets remain unchanged. |
| R01-A2 | acceptance updates every affected local plan/reminder/Coach consumer consistently; decline changes no plan and suppresses repeated presentation of that proposal. |
| R01-A3 | expiry, travel, crossing-midnight shifts, a changed eligibility state and stale proposals have explicit fixtures; no adaptation automatically extends a fast or grants medical eligibility. |
| R01-A4 | offline save, interruption and cancellation preserve the committed state/draft; accessibility exposes dates, before/after and all three choices without relying on color. |

**Success measure:** observed effort to adapt a week, correction errors and user-reported fit after that week. **Exclusions:** automatic calendar access, clinical schedule optimization, invented safe durations, retrospective goal lowering and autonomous plan changes.

## R02 Batch recipes and portions

**Classification/state:** candidate extension; specified; implementation not_started. **Owner:** IOS + DESIGN, with BACKEND for optional sync and CLINICAL for nutrition guidance. **Dependencies:** promotion decision; P2 record lifecycle, P5-01/P5-02/P5-05; [batch-recipe contract](data-and-sync.md#141-batch-recipes-and-portions-r02). **Entry if promoted:** Today/global Add → Saved → recipe builder; full saved-food history remains under the existing nested food flow.

**Problem/example:** a pot of rice and lentils or a family casserole cannot be logged accurately by treating every bowl as the same portion. Enter ingredients, explicit raw/cooked state, supported quantities, measured cooked yield or declared number of servings, then choose the portion eaten. Missing yield or nutrient data remains missing; the interface asks for the necessary information instead of inventing it.

**Behavior and states:** build a protected draft, review conversions and provenance, save a recipe version, then log a dated portion. Show insufficient-yield, unsupported-unit and conflicting-version states with an editable recovery route. Recipe correction changes a future template version; updating historical logs is a separate reviewed action. Household portions do not require household health profiles or expose another person's records. Local creation/relogging works without cloud identity.

| Acceptance ID | Required evidence / behavior |
| --- | --- |
| R02-A1 | whole-batch, serving and supported mass-based portions reconcile with the displayed ingredient amounts and declared yield, including raw/cooked distinctions and unknown nutrient fields. |
| R02-A2 | saving/retrying/relogging uses stable identity and produces one meal; editing a recipe version never silently rewrites past meals or unrelated templates. |
| R02-A3 | zero/negative yield, incompatible units, missing ingredients, offline interruption and stale edits have visible validation/recovery; no fabricated nutrient or precision is displayed. |
| R02-A4 | users can inspect/edit/delete their recipe and choose what appears in a share preview; recipe descriptions and ingredient details stay out of diagnostics and follow normal export/deletion policy. |

**Success measure:** time and correction effort for repeated home-cooked meals across selected cuisines. **Exclusions:** automatically inferred cooking yield, guaranteed allergy safety, copied recipe catalogs and automatic household sharing.

## R03 Voice and nutrition-label capture

**Classification/state:** candidate extension; specified; implementation not_started. **Owner:** IOS + DESIGN; BACKEND + SECURITY for any external route. **Dependencies:** promotion decision; P5 capture/draft/confirmation and AI evaluation; reviewed speech/OCR availability, privacy and language support; O006 for cloud AI. **Entry if promoted:** Today/global Add → food → Voice or Label, alongside existing methods.

**Problem/example:** saying “my usual breakfast with one extra egg” or scanning a package label can avoid typing. Voice produces editable text; label capture shows extracted serving information, units and nutrients alongside the source. Neither is an accepted meal until the ordinary review/confirmation flow succeeds.

**Behavior and states:** explain microphone/camera access when needed, disclose processing location before transfer, and keep existing draft content through denial, unsupported language/device, timeout, cancellation or offline failure. Use supported local processing where available and validated. An external route requires a reviewed disclosure/grant covering its exact purpose, data categories and recipients. Existing photo/AI consent does not cover raw audio: remote audio requires the new reviewed category and consent-contract extension specified in the [capture contract](data-and-sync.md#142-voice-and-nutrition-label-capture-r03). Do not silently upload audio or images as fallback. Distinguish transcribed/extracted input from confirmed label data and nutrition estimates; preserve corrections without converting estimates to measurements. Remove transient media according to canonical retention policy.

| Acceptance ID | Required evidence / behavior |
| --- | --- |
| R03-A1 | voice and label inputs create an editable draft containing source/provenance and uncertain fields; users confirm serving, units and components before exactly one dated meal is committed. |
| R03-A2 | fixtures include accents/mixed-language phrases, noisy speech, decimal separators, multiple servings per package and unreadable units; extraction errors are correctable and missing values never become zero. |
| R03-A3 | permission denial, unsupported processing, network failure and cancellation retain prior draft input and expose manual entry; no route change transfers content without an exact applicable purpose/category/recipient grant, and existing photo/AI consent cannot authorize remote audio. |
| R03-A4 | microphone state, camera controls, processing location and result review are accessible; audio/image/transcript content is excluded from diagnostics and follows the approved deletion lifecycle. |

**Success measure:** successful correction/confirmation effort by supported capture mode and language, with mode-specific failure rates. **Exclusions:** autonomous food logging, continuous listening, inferred allergy safety, unvalidated confidence percentages and promise of universal offline speech/OCR.

## R04 Supported history import and local restore

**Classification/state:** candidate extension; specified; implementation not_started. **Owner:** IOS + BACKEND + SECURITY; DESIGN owns preview/recovery. **Dependencies:** promotion decision; P2 lifecycle/export/generation rules, P3 history invariants, reviewed format samples and platform file handling. **Entry if promoted:** Me → Settings → Data tools → Import or Restore, presented as separate operations.

**Problem/example:** someone switching apps should be able to bring a supported export without re-entering history; a local-only user should understand whether a saved archive can restore eligible records. Existing export does not itself promise re-import or a backup. Support only named, versioned user-supplied formats with tested fixtures. Do not advertise Zero import until an available export format has been inspected and validated.

**Behavior and states:** select a file, parse into a bounded isolated preview, map dates/timezones/units, show accepted/duplicate/invalid/unsupported rows, and confirm the selected records. Import preserves source provenance. Restore separately validates archive integrity/version, owner, account state and current generation; a restored receipt never grants current cloud consent. Repeated input is idempotent. Imported history cannot silently create a second active fast, grant eligibility, enable medication mode, enroll a challenge or re-award events. Known erased/tombstoned lineage is rejected rather than assigned fresh IDs to evade deletion. Unknown compatibility, failed authenticated-account lineage checks where account data is involved, or an erased generation has a reasoned unavailable state. User-selected guest-file import remains local and account-free; possession of a file supplies input for that local preview, never remote account authority. Exact guest archive replacement identity/proof rules remain a contract-freeze criterion, not an implicit sign-in requirement. Sensitive archives are not automatically placed in iCloud or a shared container; users receive the normal export disclosure and choose any external destination deliberately. The portable export is unencrypted; protected temporary storage does not encrypt or recall external copies. Arbitrary externally saved/reformatted files cannot be guaranteed recognizable or erasable. The [canonical import/restore contract](data-and-sync.md#143-supported-import-and-local-archive-restoration-r04) governs these limits.

| Acceptance ID | Required evidence / behavior |
| --- | --- |
| R04-A1 | supported-format previews expose row counts, mappings, provenance, duplicates and failures before any record is committed; unsupported/corrupt/oversized files fail without changing records. |
| R04-A2 | selected valid records activate atomically in the local transaction with their required outbox entries; subsequent per-command cloud synchronization remains explicitly pending or conflicted, not an all-or-nothing remote batch. Retry, partial interruption and the declared undo boundary cannot duplicate meals/fasts or remove later unrelated edits. |
| R04-A3 | restore enforces the canonical owner/generation/deletion fences and explicit merge rules, including rejection of known erased/tombstoned lineage; cloud consent, sessions, credentials, eligibility clearance, medication mode and external authorizations are never restored as permissions. |
| R04-A4 | timezone ambiguity, overlapping fasts, newer archive schema and unavailable verification all produce reviewable recovery or refusal; cancel clears staging according to retention policy and leaves existing history intact. |

**Success measure:** correctly imported supported records and time to first trustworthy history view; separately measure successful allowed restores. **Exclusions:** scraping accounts, guessed export formats, credentials in archives, automatic iCloud backup and defeating reset/deletion protections. Exact local-only replacement identity/deletion behavior must be frozen in the canonical contract before restore is enabled.

## R05 Elective non-fasting and maintenance

**Classification/state:** upgrade; specified; implementation not_started. **Owner:** DESIGN + IOS + CLINICAL. **Dependencies:** existing onboarding/eligibility, P3 plan, P4 selected pillars, P7 rewards and P8 shared context; O002/O003 for relevant policies. **Entry:** onboarding experience choice or Me → Settings → Experience; Today reflects the effective choice.

**Problem/example:** a person may want a consistent eating routine, meal journal or maintenance focus without pursuing fasting or weight loss. This should be a positive voluntary choice, including for an otherwise eligible user, rather than a screen discoverable only after failing eligibility screening.

**Behavior and states:** choose fasting where eligible, a non-fasting routine, or maintenance-oriented preferences with selected pillars/detail. Maintenance is a user goal label, not a calculated energy prescription. Hide irrelevant fasting/weight pressure consistently across Today, prompts, reminders and awards; retain historical records. Switching while a fast or draft is active has an explicit resolution flow and never silently ends or creates a recorded fast. Eligibility still governs future fasting guidance. Clinical restrictions cannot be bypassed by changing a display mode.

| Acceptance ID | Required evidence / behavior |
| --- | --- |
| R05-A1 | an eligible or ineligible user can deliberately select appropriate non-fasting tools without an account; chosen tools remain useful without entering weight or a weight goal. |
| R05-A2 | the effective choice consistently governs visible pillars, future reminders, Coach prompts and applicable awards; missing/unselected pillars are not failure or zero. |
| R05-A3 | switching modes preserves history and resolves active fasts/drafts explicitly; switching back cannot bypass screening or silently restore inappropriate reminders. |
| R05-A4 | participation and comeback recognition work for chosen non-fasting activities with the same privacy/accessibility standards; no weight-loss-speed or restrictive-intake reward appears. |

**Success measure:** task completion and multiweek usefulness for low-tracking and non-fasting participants, without requiring weight outcomes. **Exclusions:** clinical recovery treatment, calorie maintenance formulas, automatic eligibility changes and encouragement to resume fasting.

## R06 Completed weekly experiment reviews

**Classification/state:** upgrade; specified; implementation not_started. **Owner:** IOS + DESIGN; CLINICAL reviews observation/proposal templates. **Dependencies:** enh.weekly_review, P6-03, P8-01/P8-02/P8-06; stable proposal/plan/context revisions and [canonical completion-review contract](data-and-sync.md#146-existing-feature-upgrades-r01-r05-r06-r07-r10-r11-r12). **Entry:** Explore → weekly review; Today may link to that same pending review.

**Problem/example:** after trying a user-approved reminder change for a week, the user should be able to decide whether it helped rather than receiving another unrelated suggestion. Show the original choice, applicable interval, available observations and an optional reflection. Ask whether to keep, change or stop; keeping the current plan is valid.

**Behavior and states:** pending, due, completed, skipped, insufficient-data and stale-input states remain distinct. A skipped reflection is unknown. Save a review independently from accepting any new proposal; keep/change/stop cannot autonomously change plan targets. Record which version/records supported a factual observation and refresh or explain invalidation after a correction. Keep private reflection separate from operational telemetry; cloud use follows its existing purpose boundaries.

| Acceptance ID | Required evidence / behavior |
| --- | --- |
| R06-A1 | a completed review links to the original accepted proposal, observation interval and applicable context/plan versions; it displays coverage and relevant unknowns. |
| R06-A2 | keep/change/stop and skip are equally available; a new plan change requires the normal explicit preview/acceptance and current eligibility validation. |
| R06-A3 | edited/deleted inputs, sparse data, interruption and repeated completion cannot create duplicate reviews or unsupported conclusions; absent reflection is not a failed experiment. |
| R06-A4 | reviewed copy describes observations and user-reported usefulness without causal or biological claims; reflection is editable/removable under canonical retention and consent rules. |

**Success measure:** whether users understand the observation and find the keep/change/stop decision useful, including decisions to stop. **Exclusions:** causal self-experiment claims, autonomous escalation, clinical trials, mandatory check-ins and health-effect scoring.

## R07 Constructive comeback

**Classification/state:** upgrade; specified; implementation not_started. **Owner:** DESIGN + IOS; CLINICAL reviews relevant copy/policy. **Dependencies:** P7-02/P7-05, P8-02, existing notification budget and shared context. **Entry:** a dismissible Today return card with an optional link to Explore review; no new destination.

**Problem/example:** returning after a busy period should not require backfilling every missed day or explaining an absence. Offer one optional next action suited to current goals: a simple check-in, meal log, plan review or continued break. Recognize the return independently of fasting duration or weight change.

**Behavior and states:** distinguish absence of records, declared break, changed eligibility and restored/imported history. Absence is not proof of non-adherence or failure. Dismissal persists for that return prompt; reminder budgets and quiet hours still apply. Historical awards remain subject to existing correction/erasure policy. Keep return logic deterministic and inspectable, and do not expose personal inactivity in lock-screen copy.

| Acceptance ID | Required evidence / behavior |
| --- | --- |
| R07-A1 | return candidates use the documented local-date/rule version and current context; no fabricated missed actions, lost health progress or retrospective penalties are shown. |
| R07-A2 | one useful next action, a plan/break option and dismissal are available without compulsory backfill; non-fasting users receive equally suitable choices. |
| R07-A3 | repeated opens, sync/import, clock/zone changes and retries do not duplicate awards or nagging; existing weekly consistency and historical gap streak remain separately labeled. |
| R07-A4 | safe stopping, prolonged planned breaks and changed eligibility never trigger compensatory fasting, lower-intake pressure or automatic extra reminders. |

**Success measure:** ease of completing a chosen next step and reported pressure after returning, with voluntary return observed separately. **Exclusions:** guilt-based streak repair, paid streak protection, inferred reasons for absence and increased restriction as compensation.

## R08 Meal planning and groceries

**Classification/state:** candidate extension; specified; implementation not_started. **Owner:** DESIGN + IOS; BACKEND only for separately reviewed synchronization/sharing. **Dependencies:** promotion decision; stable saved-meal/recipe contracts, P2 lifecycle and relevant P5 guidance review. **Entry if promoted:** Today food card → Plan meals, with saved meals and editable groceries nested in the food flow.

**Problem/example:** choose familiar meals for a few upcoming days and reuse leftovers instead of starting from an empty log. Users may enter time, dietary and budget preferences. Build an editable shopping list from selected recipes/portions and explicitly marked pantry items; do not invent pantry stock, prices or consumed meals.

**Behavior and states:** distinguish planned, changed, skipped and logged meals; converting a plan to a consumed meal uses normal review and a new record identity. Show incomplete recipe quantities, incompatible units, stale versions and unavailable suggestions rather than silently resolving them. Local plans/lists work without an account. A manually shared grocery list excludes personal intake, weight, medication, fasting and goals unless separately selected through an authorized report flow.

| Acceptance ID | Required evidence / behavior |
| --- | --- |
| R08-A1 | meal plans and grocery lists remain separate from consumed records, totals, HealthKit writes and awards; checking off an item never logs food. |
| R08-A2 | supported ingredient quantities combine reproducibly with explicit unit handling; recipe/yield/portion changes have a visible recalculation preview and preserve user edits. |
| R08-A3 | absent prices, quantities or pantry knowledge remain unknown; offline editing, duplicate conversion and stale recipe changes have tested recovery without lost lists or duplicate meals. |
| R08-A4 | sharing uses a selected-field preview and native share sheet; household convenience does not imply shared health accounts, private records or allergy certification. |

**Success measure:** effort to prepare/reuse a realistic plan and number of corrections needed in its list, not compliance with a restrictive menu. **Exclusions:** grocery purchasing, live retailer pricing, automatic purchases/messages, medical diets and forced consumption targets.

## R09 Appointment-ready report

**Classification/state:** candidate extension; specified; implementation not_started. **Owner:** IOS + DESIGN + SECURITY; CLINICAL reviews labels and limitations. **Dependencies:** promotion decision; P2 export, P6 reconciled history; P4 medication gates if selected; accessible export renderer and privacy review. **Entry if promoted:** Me → history or Settings → Data tools → Report.

**Problem/example:** a user wants a readable selected-period record for a clinician or dietitian, rather than a large machine-readable archive. Choose dates, data categories and optional user-authored questions. Generate an accessible factual report with source labels, units, observation counts and gaps. Medication/symptom inclusion is explicit and unavailable when its underlying capability is not permitted.

**Behavior and states:** preview exactly what will leave the app, omit/redact categories, and deliberately export/share. Show no-data, sparse-data, stale-selection, render failure and cancelled states; do not claim delivery because a share sheet opened. Rendering is deterministic from a versioned selected snapshot. Edits/deletions before sharing invalidate the generated preview and require refresh/review; scoped erasure purges affected app-controlled temporary copies rather than preserving deleted payloads as a historical report. Already externally shared copies cannot be recalled or silently updated. Temporary report files use approved protection, expiry and deletion controls under the [report contract](data-and-sync.md#145-user-selected-reports-r09). A report is neither a complete account archive nor a statement of clinical significance.

| Acceptance ID | Required evidence / behavior |
| --- | --- |
| R09-A1 | selected dates/categories reconcile with the same source records and derived-summary rules used by history/export; unknown, estimated, imported and user-entered values remain distinct. |
| R09-A2 | the preview exposes the exact included fields and user questions; a deselected journal, medication or symptom category appears nowhere in the document, metadata or filename. |
| R09-A3 | large text/accessibility equivalents, missing data, correction/deletion invalidation, render failure, cancellation and temporary-file expiry have evidence; scoped erasure purges affected app-controlled output and no credentials or consent tokens are embedded. |
| R09-A4 | report labels describe user records and reviewed limitations without diagnosis, medication advice, causal claims or automatically generated clinical conclusions; external sharing is user initiated. |

**Success measure:** user/professional-reviewer comprehension and time to locate selected facts, with no claim of improved clinical outcomes. **Exclusions:** automatic clinician transmission, electronic medical record integration, prescription decisions and generative medical summaries.

## R10 Why-this explanations

**Classification/state:** upgrade; specified; implementation not_started. **Owner:** DESIGN + IOS; CONTENT/CLINICAL own reviewed explanatory copy. **Dependencies:** relevant P5/P6/P7/P8 records/rules, shared context and privacy controls. **Entry:** a consistent “Why this?” or source/assumption action on a meal estimate, goal, insight, award or proposal; it returns to the initiating route.

**Problem/example:** a user seeing a suggested schedule or protein summary should understand what information influenced it and how to correct that information. Present the rule/model version, relevant inputs, assumptions, observation coverage and last update in plain language. Missing evidence leads to a concise unavailable explanation, not invented precision.

**Behavior and states:** exact records remain private and accessible only under their normal permissions. Link to authorized correction or preference-forgetting actions. Distinguish user confirmation from measured nutrition; show whether data has changed since the result was produced. An explanation displays provenance and reviewed rationale, not hidden model reasoning. It must be useful without requiring a cloud chat.

| Acceptance ID | Required evidence / behavior |
| --- | --- |
| R10-A1 | every supported explanation names its source/rule version, relevant inputs or categories, coverage/unknowns and last evaluated state, consistent with the displayed result. |
| R10-A2 | correcting/removing an input invalidates affected projections/proposals through the canonical lifecycle; the view identifies stale results instead of presenting them as current. |
| R10-A3 | correction/forget routes require normal ownership/consent validation and return focus to the initiating screen; a hidden medication mode cannot be exposed through a generic explanation. |
| R10-A4 | users can distinguish observed records, estimates and general educational content in accessibility testing; no unsupported confidence percentage, measured metabolic claim or privileged internal prompt is displayed. |

**Success measure:** comprehension of why a result appeared and successful correction of a mistaken input. **Exclusions:** exposing secrets/system prompts, fabricating model confidence and making general education look personalized without evidence.

## R11 Regional-food benchmarks and later languages

**Classification/state:** upgrade with a later-translation candidate component; specified; implementation not_started. **Owner:** QA + CONTENT + IOS/BACKEND; CLINICAL reviews nutrition/health-language material. **Dependencies:** P5-05/O006, food-source licensing and model/route evaluation; later translation promotion plus D024/territory review. **Entry:** existing food capture/review and language-ready UI; future language choices remain in Settings, not a new tab.

**Problem/example:** mixed dishes, shared plates and familiar portions should be evaluated explicitly instead of assuming strong performance from generic food examples. Define the launch food/cuisine benchmark with target users, supported sources, mixed meals, sauces/oils, customary portions and correction tasks. User-authored cuisine preferences must not become inferred ethnicity or religion.

**Behavior and states:** record source/model/version and supported regions/languages; show a manual path for uncertain or unsupported foods. Measure initial estimates and corrected results separately. English remains the launch language with localized dates/units/resources. Additional translations require a separate approved scope, reviewed terminology/content and native accessibility tests; do not claim that localizable strings make the whole library multilingual. Speech/label tests apply only if R03 is promoted.

| Acceptance ID | Required evidence / behavior |
| --- | --- |
| R11-A1 | before live food AI, freeze a representative benchmark and slices with documented inclusion/limitations, reviewer-approved evaluation criteria, failure/correction outcomes and model/source versions; no benchmark result is presumed passed. |
| R11-A2 | mixed dishes, hidden ingredients, customary portions, sparse descriptions and unsupported foods expose correction/manual fallback; accepted corrections survive later reuse without inventing absent nutrients. |
| R11-A3 | English UI respects locale units/numbers/dates and declared food aliases; supported-language and unavailable-language states remain accurate across capture, Coach and learning. |
| R11-A4 | any later language launch requires recorded promotion, translation/content/clinical review as applicable, typography/RTL where applicable, assistive-technology and regression evidence; users can select a language without inferred demographic profiling. |

**Success measure:** correction burden and performance/failure distribution by declared benchmark slice; later language task completion evaluated separately. **Exclusions:** universal cuisine accuracy, inferred ethnicity/religion, unreviewed medical translations and silently expanding English launch scope.

## R12 Data-status screen

**Classification/state:** upgrade; specified; implementation not_started. **Owner:** IOS + DESIGN; BACKEND/SECURITY for connected status contracts. **Dependencies:** P2 local lifecycle/sync, P4 source imports and P9 Watch reconciliation as introduced; no dependency on cloud availability for the local view. **Entry:** Me → Settings → Data status, with contextual links from a pending/error indicator; Connected data and Account/sync retain their canonical control routes.

**Problem/example:** a user should know whether a meal is safely saved on the phone, waiting to sync, or blocked by a conflict. Display local-save state separately from cloud queue, last successful source import and paired-device pending status. A network request or last attempt is not a successful synchronization.

**Behavior and states:** show local-only, saved locally, pending, syncing where known, up to date for the named scope, stale source, failed, conflict and protected-data-unavailable states. Explain a useful next action: retry an eligible job, reconnect a source, inspect a conflict, or continue locally. It is a read model over canonical stores/jobs, never an independent truth source or repair database. Avoid made-up completion percentages and health payloads in technical detail. Sync/deletion/withdrawal boundaries retain their normal precedence.

| Acceptance ID | Required evidence / behavior |
| --- | --- |
| R12-A1 | status separates durable local saves, pending commands, server acknowledgement and source last-success/last-attempt; “up to date” is scoped and never inferred from network reachability alone. |
| R12-A2 | offline restart, locked data, revoked credentials, consent withdrawal, source failure and Watch pending actions show accurate bounded states without blocking available local functions. |
| R12-A3 | retry/reconnect/conflict actions route through existing authorized idempotent commands; they cannot revive deleted generations, bypass consent or silently overwrite a conflicting record. |
| R12-A4 | accessible explanations avoid health values, credentials and raw server errors; the user can identify where their data is saved and what action, if any, is needed. |

**Success measure:** user comprehension of local versus connected state and successful recovery without duplicate/lost records. **Exclusions:** new sync authority, unrestricted repair controls, claimed cloud backup when sync is off and guaranteed immediate platform delivery.

## Handoff and next actions

P0-07 completes documentation and independent review only. Existing P0-02/P0-03/P0-04/P0-05 contract, security, clinical/content and toolchain preparation remains eligible; P0-06 continues the simulator accessibility and moderated native task work. Product/contract/QA owners must resolve a mismatch before dependent implementation, rather than duplicating models or weakening gates.

For every promoted candidate, record the requirement IDs, owned paths, data/permission changes, migration implications, fixture and device obligations, cost/availability constraints, rollback and next package in its task brief. No existing data migration is performed by this documentation update. For upgrades, incorporate the linked acceptance IDs into the existing package brief and test plan while preserving all original baseline criteria. The full release remains governed by the unchanged mandatory baseline, accepted improvements and P10 evidence.
