# Task Handoff: P0-06 current public navigation evidence

## Identity and result

- Task/work package: P0-06-current-navigation-evidence / P0-06.
- Owner: `/root/security_review`; independent acceptance/integration: LEAD.
- Result: bounded source investigation complete; the specific current destination-order and conditional Meds-position criteria remain blocked by insufficient positional evidence.
- Date: November 14, 2026, America/Phoenix. Retrieval timestamps are UTC; no relative App Store date is converted by guess.
- Baseline: existing NAV-01–13 packet and P0-06 prototype protocol. No native behavior or implementation requirement is verified by this subtask.

## Changes and findings

Added the [task brief](../tasks/P0-06-current-navigation-evidence.md) and [source register](../../evidence/P0-06-current-navigation-evidence/sources.json), with raw public response snapshots, retrieval hashes, [media provenance/observations](../../evidence/P0-06-current-navigation-evidence/media.json) and a [nine-panel review sheet](../../evidence/P0-06-current-navigation-evidence/apple-review-sheet.jpg). These are segregated competitor-research files, not product assets.

The official [Apple lookup](https://itunes.apple.com/lookup?id=1168348542&country=us) reports **8.1.0**, released **2026-11-12T17:49:33Z**. That exact timestamp establishes listing metadata freshness, not the build/date of each marketing image. All nine current linked iPhone panels were fetched at full 1290×2796 resolution and visually inspected; none shows a complete bottom navigation bar. Two phone composites linked from the current [Zero homepage](https://zerolongevity.com/) likewise crop or omit navigation, with no image build/version stamp. No mode-off or mode-on position is inferred from those crops.

The current [US App Store notes](https://apps.apple.com/us/app/zero-fasting-food-tracker/id1168348542) continue to support an optional Settings-enabled Meds tab and Explore guidance. Prose does not specify left-to-right positions. Current official help searches and the [blog index](https://zerolongevity.com/blog/) yielded no adequate new positional capture in the inspected material. The official video-channel fetch was throttled; targeted primary-source video queries found no adequate evidence, and this packet does **not** claim to have inspected every official video. Legacy WordPress search endpoints failed and are recorded as unavailable rather than treated as evidence of absence.

The older official PDF and Timer/Coach screenshots in the prior packet remain historical. Neither their continued hosting nor an updated article date establishes the current 8.1 navigation. **Current base ordering and Meds insertion both remain unknown.** No second Food tab or any specific insertion position is invented.

## Verification evidence

| Command/review | Environment/scope | Actual result | Evidence |
| --- | --- | --- | --- |
| Official public page/lookup/help retrieval | Read-only HTTPS, no account or payment | 8.1.0 metadata, nine screenshot URLs and bounded help/home/blog observations; failed endpoints identified | `evidence/P0-06-current-navigation-evidence/retrievals.json`, `sources.json` |
| Full linked-media visual inspection | Nine iPhone marketing panels plus two official-homepage composites | Eleven inspected sources omit complete navigation; no current order/mode position established | `media.json`, `apple-review-sheet.jpg` and linked local media |
| JSON/hash/coverage cross-check | Owned evidence only; public source bytes and metadata | Passed structural consistency; all media files match recorded SHA-256 | `cross-checks.json` |
| `python3 scripts/validate_plan.py` | Current documentary workspace | Passed structural plan/link checks | `plan-validation.txt` |

No native prototype, user/VoiceOver study, simulator/device, persistence, backend, clinical or model test ran. No code/mutation score is introduced by this source-only task; the user's complete phase testing/mutation gate remains separate.

## Remaining risks and exact blocker

P0-06 still needs adequately current, dated/versioned **complete** iPhone bottom-navigation captures showing base order with medication mode off and optional Meds insertion with mode on. Public official screenshots/source evidence can satisfy the observations when sufficient; an authorized walkthrough fills only remaining gaps. Login or purchase is not made a new mandatory condition.

O010/O013 remain the owners of that positional gap. Native route/draft/focus behavior, ordinary/disrupted/comeback findings, participant/accessibility evidence and actual build/mutation results remain distinct P0-06 obligations. A successful metadata lookup or screenshot review cannot close them.

## Integration, migration and next task

No canonical product/order, backlog/status, consent, schema or deployed configuration was changed. No migration or rollback is required. Research media must remain in evidence and never be embedded as the original app interface. No sign-in, installation, purchase, third-party contact, recruitment, publication or production action occurred.

LEAD can attach this packet to the current P0-06 evidence and independently inspect the review sheet. Continue the separately assigned original SwiftUI prototype and remaining P0 work. Resolve the positional source gap from adequate current official media or a permitted walkthrough, then reconcile the canonical navigation contract through LEAD; keep the full phase gate open until its actual acceptance and the user's strictly-above-95% mutation rule pass.
