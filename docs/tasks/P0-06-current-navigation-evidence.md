# Task Brief: P0-06 current public navigation evidence

## Identity

- Task/work package: P0-06-current-navigation-evidence / P0-06.
- Owner: `/root/security_review`, engineering evidence review; LEAD owns integration and independent acceptance.
- Baseline: November 14, 2026 workspace with [prior source packet](../../evidence/P0-06-navigation-alignment/sources.json) and [prototype protocol](../reviews/P0-06-prototype-protocol.md). No native build or authenticated competitor session exists.
- Affected requirements: navigation prerequisite for Today/Explore/Me, medication.mode, food entry and Me history/challenges; no implementation requirement is verified by a source observation alone.

## Outcome and read first

Investigate official current public iPhone screenshots/video/help and App Store material to establish actual left-to-right base destination order and optional Meds insertion where directly visible. Follow README/status/decisions/phase plan/P0-06 backlog/workflow plus product §3, existing source packet and protocol. Current screenshots or an authorized walkthrough can establish individual observations; listing tab names in prose is insufficient for positional evidence.

## Owned scope

- This task, `docs/handoffs/P0-06-current-navigation-evidence.md`, `evidence/P0-06-current-navigation-evidence/` only.
- No shared product/state/decision/source record edits; report conclusions and gaps to LEAD.
- Public read-only primary sources only. No sign-in, app installation/account creation, purchase, contact, participant recruitment, publication or production action.
- Preserve URL, retrieval date, version/date provenance, direct visual observations and limitations. Competitor assets remain research evidence and are never copied into product resources.

## Acceptance and verification

| Criterion | Evidence required | Failure behavior |
| --- | --- | --- |
| Base destination order | Current official complete bottom navigation with source/date/version provenance and explicit observed left-to-right labels | Leave unknown when images crop navigation or cannot be dated sufficiently. |
| Conditional Meds placement | Current official mode-on navigation showing all adjacent destinations; mode-off comparison where available | Keep insertion conditional/unknown when only a card/title or prose appears. |
| Honest bounded evidence | Source register distinguishes current observation, historical conflicting imagery, inferred context and unverified facts | No native/prototype/user/accessibility claim or guessed order. |

Checks: inspect full-resolution official media, compare against prior NAV-01–13 evidence, validate JSON/paths and run the plan validator after documentation changes. This source-only task adds no executable product logic or mutation-test result.

## Data/security, open items and integration

Use public product media only; no personal health records or credentials. Sensitive public illustrative screenshots remain segregated research evidence. No migration or consent change occurs. Missing current mode-off/mode-on visibility remains O010/O013; full Xcode/prototype/participant/accessibility evidence stays separate. Hand off exact observations and source hashes; LEAD alone may reconcile canonical ordering after independent review. P0 and the user's full phase/mutation gate remain open.
