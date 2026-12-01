# Zero iOS research and build brief

Research refresh: November 14, 2026. This document explains the product to build from public evidence. It is a planning artifact; no native application, backend integration, clinical validation or release readiness is established by this review.

The target is a free, original iPhone fasting and food app that covers the documented observable capabilities of Zero Core and Plus. iPhone implementation comes first; Watch and the remaining Apple surfaces follow their dependencies. Android is outside the current build. Original interface assets, content and independently reviewed algorithms remain required.

Use the [feature inventory](../output/zero-feature-parity.json) for individual requirements, the [consolidated source refresh](../evidence/planning/2026-11-14-zero-research.json) for retrieved evidence and limitations, and [sources](sources.md) for reference maintenance. [Product and design](product-and-design.md) specifies our actual interaction contract. [Decisions](decisions.md), [architecture](architecture.md), [data and sync](data-and-sync.md), [security and privacy](security-and-privacy.md), and [quality gates](quality-and-testing.md) govern implementation.

## What changed in this refresh

The baseline now has 91 requirements in 13 groups: all 83 earlier requirements remain, with seven medication requirements and `habits.daily_recap` added. The 18 improvements stay separate, giving 109 tracked requirements. This research refresh originally assigned them across 60 work packages. The later [product-audit roadmap](product-roadmap.md) adds a documentation package and separates local fasting work from synchronization, bringing the current backlog to 63 packages without changing the 91-feature competitor baseline. These are planning assignments, not implemented features; [backlog.json](backlog.json) owns their current states.

The App Store page lists medication-related tracking, reminders, symptom history, estimates and guidance, plus a pillar recap; the prior release describes topic discovery and a weight glance. Its visible version labels are 8.1.0 “2d ago” and 8.0.0 “Nov 5”; exact release dates were not inferred. [App Store listing](https://apps.apple.com/us/app/zero-fasting-food-tracker/id1168348542).

Those observations expand the public baseline. Their implementation in our app follows the independent routes, consent rules, validation and unavailable states below. Public release notes do not reveal a complete medication model, a private scoring equation or all signed-in interactions.

## November 29 follow-up

Apple's U.S. listing and lookup show Zero 8.1.1. The changed public gallery still does not establish a complete tab bar or the placement of Meds in both modes. The GLP-1 illustration depicts injection-site and pain labels. O013 and O015 own verification and disposition of these depicted details before adding fields or behavior. [App Store listing](https://apps.apple.com/us/app/zero-fasting-food-tracker/id1168348542) · [Apple lookup](https://itunes.apple.com/lookup?id=1168348542&country=us)

Zero's help describes basic timer actions offline, meal logging with connectivity, a rolling week of free tracked history, and scrolling to the timer to end a fast. These are task-level baselines for testing the planned offline meal, full free history and stop-discoverability experience. They are published observations and may vary by build or tier. The 91-item inventory remains the baseline. [Offline use](https://zerofasting.zendesk.com/hc/en-us/articles/55737777257115-Using-Zero-Without-an-Internet-Connection) · [Free access](https://zerofasting.zendesk.com/hc/en-us/articles/55193563343003-Is-Zero-still-free-Understanding-the-free-experience-and-Zero-Plus) · [Ending a fast](https://zerofasting.zendesk.com/hc/en-us/articles/56043520326171-Starting-and-Ending-a-Fast)

## Scope matrix

This matrix groups our planned equivalent; counts match the canonical inventory. Product routes are our design choices.

| Group | Requirements | Planned equivalent and primary route | Delivery ownership |
| --- | ---: | --- | --- |
| fasting | 12 | Start/end, goals, displays, corrections, presets and summaries in Today and Me | P3 / IOS |
| fasting_estimates | 4 | Reviewed educational detail separated from the authoritative fasting clock | P8 / IOS + CLINICAL |
| food | 10 | Photo, text, barcode, reusable meals, component review, corrections and sharing in the nested Today/global Add food flow | P5 / IOS + BACKEND |
| protein | 4 | Explained targets, daily summary and suitable meal suggestions | P5 / IOS + CLINICAL |
| habits | 7 | Selected pillars, goals, water, private reflection, timeline and recap in Today | P4 / IOS |
| progress | 7 | Calendar, complete retained history, measurements, charts and cautious comparisons | P6 / IOS |
| motivation | 10 | Awards, consistency and challenge attempts/history in Me; challenge discovery/join in Explore | P7 / IOS + BACKEND + DESIGN |
| notifications | 5 | Separate personal, nutrition, guidance and content preferences | P3/P4/P8 / IOS |
| education | 4 | Original reviewed multimedia, topics/search, bookmarks and permitted offline access in Explore | P8 / CONTENT + IOS |
| ios_integrations | 10 | HealthKit, approved partners, widgets, Watch, intents and supported quick actions | P4/P9 / IOS + BACKEND |
| account_data | 8 | Optional identity, private sync, profile, export, reset, deletion and locale support | P2 / IOS + BACKEND |
| safety | 3 | Reviewed eligibility, easy stopping and responsible evidence boundaries throughout | CLINICAL + IOS |
| medication | 7 | Optional records and context, using optional Meds and Explore learning | P4-06/P4-07/P8-07 / IOS + CLINICAL |

## User flows following Zero’s navigation

| User intent | Route and behavior in our app | Canonical flow |
| --- | --- | --- |
| Plan a day and track a fast | Today → Plan → reviewed choice → Start → End → summary; inspect/correct actual timestamps | U01–U02 |
| Record and correct food | Today food card or global Add → capture/describe/scan/manual → component/portion review → confirm; preserve correction and undo paths | U03 |
| Track selected habits | Today → selected card → log/edit → source-labeled timeline or daily recap; unknown differs from zero | U04 |
| Inspect records and trends | Me → calendar/chart/ledger → underlying entries; optional Today weight glance opens the same detail | U05 |
| Understand an award or challenge | Me → Achievements; Explore → challenge discovery/join; Me → Profile → active attempts or Achievements → completed challenges | U06–U07 |
| Learn or receive bounded guidance | Explore → Learn topics/search or Coach → reviewed material or one proposal → accept/edit/decline | U08 |
| Manage reminders and Apple surfaces | Settings → category/privacy controls; supported actions share normal domain validation | U09 |
| Use local tools or connect an account | Continue locally; optional account and purpose consent → sync; separate export/reset/delete flows | U10 |
| Use medication tools | Me → Settings → enable Meds → reports/reminders/history; reviewed material in Explore | U11 |

The user explicitly selected feature and navigation alignment after this research refresh. Today, Explore and Me are the source-supported base destinations; Settings enables an optional Meds tab. This supersedes the former Food/Progress/Guide split. Food remains a Today/global Add flow, and Plan remains a nested Today route. Exact current tab order and Meds insertion remain evidence gaps under P0-06/O013. Each tab preserves its own navigation. Global Add is a sheet. End fast stays reachable without scrolling through a feed. Native SwiftUI rebuilds reviewed designs; the [HTML concepts](../output/fasting-ios-concepts.html) remain illustrative references.

## Evidence details and unresolved conflicts

The source refresh supports several useful food-flow details: a photo can include typed portion/exclusion context; supported iPhone cameras expose flash; reusable suggestions consider recency and frequent use. Our review step must preserve accepted exclusions and user corrections. The published score description names target proximity, calorie efficiency and meal protein density, while leaving the equation and calibration undisclosed. [January update](https://zerolongevity.com/blog/quick-update-were-hard-at-work-on-zero-plus-improvements/), [Protein Score introduction](https://zerolongevity.com/blog/meet-the-new-zero-plus/).

Keep the following uncertainties visible rather than choosing whichever source is easiest to implement:

| Evidence issue | Current treatment |
| --- | --- |
| Water interactions | The May update says fixed increments were removed; later help still describes increments, sliding and exact totals. Cover the documented modes and keep the conflict recorded. |
| Mood journal entitlement | Comparison art and current listing differ. Our access remains free; the source discrepancy still needs hands-on resolution. |
| Completion-summary lifetime | Help describes one hour in the app and 15 minutes on companion surfaces; widget help separately says 10 minutes. Our selected 15-minute recent presentation is explicit across surfaces; history remains accessible. |
| Siri setup | Older setup instructions and newer release descriptions differ. Our App Intents need actual availability/device verification. |
| Presets, awards and challenges | Public sources do not expose a complete current catalog or every boundary rule. O013 retains the authorized walkthrough requirement. |
| Personalized calculations | Score, metabolic and medication formulas, exceptions and validation cannot be recovered from marketing descriptions. O003/O004/O015 require independent review. |

Water observations come from the [May update](https://zerolongevity.com/blog/quick-update-whats-new-in-zero/) and [water help](https://zerofasting.zendesk.com/hc/en-us/articles/47036746293019-Water-Logging). The remaining affected requirement records retain their source URLs, unknowns and conflicts in the inventory. A visible article update, a relative store label and an image transport timestamp are different date types; record them separately.

No signed-in or paid-account walkthrough was performed. No purchase, provider integration test or real-device Zero inspection is implied. Public webpages and depicted screens establish reported capabilities, with their stated limitations. They do not establish private implementation details, clinical effects or a complete current catalog. The existing PNGs and HTML QA establish only historical concept evidence.

## Deliberate product choices

The equivalent uses our own access and interaction model:

- All launch functions are free, without trials, subscriptions, purchases, ads or premium flags.
- Suitable local records, manual food/habit entry, history and export work without an account. Local medication recordkeeping follows the same boundary; cloud AI, sync and social require an optional free account and separate purpose consent.
- Offline changes persist with their outbox entry and reconcile through the canonical revision, idempotency, deletion and generation rules. Missing data never becomes zero.
- Native layout, artwork and learning content are original. The screen hierarchy and navigation closely follow the documented Zero flows; branding, graphic assets and content remain original.
- Reviewed deterministic rules own eligibility and targets. Estimates remain labeled and unavailable when their evidence or inputs are inadequate. AI cannot change records or plans without validated user approval.
- Stopping a fast remains easy. Awards encourage suitable plans, nourishment, learning and returning. Medication records cannot become dose-escalation or rapid-weight-loss rewards.

These are independent implementation choices. Exact proprietary formulas, copied assets and copied health claims are outside the parity definition.

## iPhone-first delivery and remaining gates

1. Complete bounded P0 source/contract, design, toolchain and review-plan work. Freeze accepted fixtures and name unresolved gates. P0 identifies the clinical review plan; it does not impersonate completed clinical approval.
2. Build P1 source-aligned base and conditional-tab navigation, accessible components and test entrypoints, then P2 protected local persistence and lifecycle behavior. A phone shell or synthetic-data demonstration must state its limited coverage.
3. Deliver dependable P3 fasting and P4/P5 local tracking flows, then reconcile P6 history. P4-06/P4-07 isolate medication recordkeeping from later modeling; actual clinical configuration is required before enabling affected live guidance.
4. Integrate motivation, reviewed learning and personalization against stable records. Keep the 18 improvements separately traceable so a bounded early phone milestone is not forced to include every enhancement at once.
5. Integrate and verify Watch, widgets, intents and approved partner adapters when their contracts, access and devices exist. Their later scheduling does not remove them from full mandatory parity.
6. Claim a full release only after the baseline, separately required improvements and P10 evidence gates reconcile. An unresolved mandatory estimate or unavailable partner cannot be hidden and counted as implemented parity.

Open decisions still cover branding/layout review (O001/O010), clinical eligibility and numeric rules (O002–O004), vendors/regions/AI/partner access (O005–O007), signing and devices (O008/O011), original content (O009), privacy/legal review (O012), hands-on source gaps (O013), exact tool locks (O014), and medication review (O015). Each blocks its affected criterion rather than all independent synthetic foundation work.

O015 needs qualified medication, regulatory, model and privacy review before the affected capability is enabled. Our app cannot prescribe, change a dose, provide missed-dose instructions, infer drug efficacy from weight changes or invent a half-life to unblock an estimate. Code, integration tests, device evidence and qualified approvals remain future work; the current deliverable is a clearer build specification.
