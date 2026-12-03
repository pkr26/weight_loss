# iOS implementation and security map

Audit snapshot, November 29, 2026. This crosswalk maps the [screen register](product-and-design.md#screen-register) to delivery packages and verification surfaces. Work state comes from [project status](status.json) and [backlog](backlog.json). P0 has reviewed preparation and an isolated synthetic navigation study with a 19-test iPhone 17e Simulator baseline. Native product verification is 0 of 109 requirements. All 133 full QA scenarios and 25 full security cases are unrun, and all 38 security controls await implementation evidence. [Simulator regression](handoffs/P0-06-latest-native-regression.md)

The screen register covers 68 iPhone entries including five candidates, six Watch entries, and five extension entries. Refresh the interactive snapshot from the current registry with `python3 scripts/render_implementation_map.py`. The check fails when a registered screen has no crosswalk entry.

## Phase to screen, system and evidence

More than one phase can contribute to a screen. Under D045, physical execution across these surfaces is due in the [P10-03 verification ledger](deferred-device-verification.md). Candidate ID rows are discovery scope. Gate identifiers reference the [security capability gates](security-and-privacy.md#auditable-capability-gates) and [quality gates](quality-and-testing.md#8-phase-and-release-gates).

| Phase | User-visible surfaces | Implementation boundary | Evidence to collect |
| --- | --- | --- | --- |
| P0 | Synthetic Today/Explore/Me, conditional Meds, Add and route recovery | SwiftUI study and Foundation state, isolated receipt, versioned contract fixtures and threat model | The frozen 26-test native baseline passed on iOS Simulator 27.2. Independent Release cases cover largest-text End in system Light and Dark across compact and large simulators, plus Increase Contrast on iPhone 17e. Participant findings, remaining accessibility variants and the complete phase mutation result are open. SG0 |
| P1 | O01–O09 shells, Today/Explore/Me shells, optional Meds, Add, S01/S02/S10/S11 | Generated signed-target configuration, typed router, modular domain, design tokens and permission education | P1-01/P1-03/P1-05, cold/warm entry and large text. P1-06 carries reproducible builds and signed-target baselines. SG1 preparation |
| P2 | O08, S05/S06/S15, consent, merge, conflict and destructive-action sheets | Protected SwiftData and outbox, identity, authenticated gateway, Postgres RLS, revisions and lifecycle | P2-01–P2-05, on-device storage, account boundaries, offline retry, consent withdrawal, export/deletion and restore. SG1/SG2 |
| P3 | O02/O05/O09, T01–T05, S03/S07, safe stopping and local correction | Timestamp domain, reviewed policy, canonical session store, reminders and conflict recovery | P3-01–P3-07, small phone/VoiceOver End, interruption, DST and duplicate-safe restart. Q-SAFE/Q-TIM/Q-EDIT/Q-NOT |
| P4 | T06–T12, P04/P10, S04/S15, conditional Meds | Local habits, measurements and medication reports, granular HealthKit, approved provider adapters | P4-01–P4-07, source removal/dedup, denied and no-data states, lock/redaction, partner revocation and medication approval. SG4 |
| P5 | F01–F08, P09 share preview | Local journal, portions and saved-meal drafts. Optional AI uses scoped gateway/private media and editable estimates | P5-01–P5-05, manual offline loop, uncertainty, rejection/cancellation, ephemeral cleanup, no silent provider fallback. SG3 |
| P6 | P01–P04, T08, S14 | Swift Charts plus accessible ledger, source/sample coverage, derived-data invalidation | P6-01–P6-04, sparse vs missing, hidden weight, unit switches, edits, deletion and chart/ledger/export reconciliation |
| P7 | T14, P05–P09, G01 challenge discovery | Versioned achievement/attempt ledgers and private audience-scoped share projections | P7-01–P7-05, reuse of the same attempt identity, visibility expiry/revocation, comeback with weight and fasting hidden. SG4 |
| P8 | T13/T14, P11, G01–G08, S02/S07–S09/S11/S14 | Effective dated context, explicit plan proposals, original reviewed content, bounded coach and estimates | P8-01–P8-07, stale/cancel/forget behavior, offline fallback, shared projection contract and qualified review. SG3 |
| P9 | W01–W06 and E01–E05, privacy settings, optional Live Activity | Phone authority, minimal App Group projection, Watch queue, WidgetKit and App Intents | P9-01–P9-05, simulated stale/relocked/reconnected controls, safe End, no private payload across surfaces. Signed physical checks are due at P10-03. SG4 |
| P10 | Store listing, onboarding/support/privacy, reviewer access and all enabled surfaces | Signed shipping archive, release config, incident response, retention and operational rollback | P10-01–P10-05, archive/disclosure reconciliation, independent mobile/API review, backup recovery and drills. SG5/SG6 |

## Representative user journeys

| Phase | Entry | Action | Result or recovery |
| --- | --- | --- | --- |
| P0 | Synthetic Today | Open Add, switch destinations | Draft and focus return to their origin |
| P1 | Welcome | Continue as guest | Today shows the next relevant action |
| P2 | Me → Data tools | Confirm account deletion | Offline pending, failure or completion |
| P3 | Today → Active fast | End early | One recorded end, or a visible unsaved state |
| P4 | Today → Weight | Skip the goal or add a measurement | Optional, source-labeled history in Me |
| P5 | Add → Saved meal | Edit a portion offline | Confirm one new journal record |
| P6 | Me → Trend | Inspect a gap or correction | Accessible source ledger and coverage |
| P7 | Explore → Challenge | Inspect and join | Same attempt appears in Me |
| P8 | Explore → Weekly review | Review one next step | Keep, edit or decline |
| P9 | Watch → Fasting | End while phone is unreachable | Queued or unavailable, then reconciled |
| P10 | App Store → First launch | Review privacy and continue locally | First usable action and discoverable support |

## Screen ownership crosswalk

The groupings preserve each original screen ID. Owning task briefs can attach exact route state and build evidence to the group.

| Screen IDs | Implementation packages | Key visual states |
| --- | --- | --- |
| O01/O03/O04/O06/O07 | P1-03, P1-05, P4-03, P5-02 | Guest choice, optional input, just-in-time permission and denial |
| O02/O05/O09 | P1-05, P3-01, P3-02 | Reviewed eligibility, skip, non-fasting and real first-day state |
| O08, S01/S05 | P1-05, P2-02, P2-03 | Guest, recovery, merge preview, account switch, pending and conflict |
| T01–T05, S03/S07 | P3-01–P3-07 | Idle, active, stop, history correction, reminder denial and storage failure |
| T06–T08/T12, P04 | P4-01, P4-02, P4-05, P6-01 | Optional units/goals/weight, unknown values, provenance and record edits |
| T09–T11, P10 | P4-06, P4-07 | Disabled, empty, dose/symptom draft, private notifications and retained history |
| T13/T14 | P7-02, P8-01, P8-02 | Date/expiry, stale proposal, dismissal and continued pause |
| F01–F07 | P5-01, P5-02, P5-03, P5-05 | Draft, offline manual, ambiguous portions, confirmation, retry, undo and saved-template choice |
| F08 | P5-04, P5-05 | Target unavailable, estimated values and source disclosure |
| F09/F10/F11 | R02/R03/R08 candidates | Batch yield, voice/label permission and formulation, planned versus recorded meals |
| P01–P03 | P6-01–P6-04 | Empty, sparse or stale trend, corrected source, accessible ledger |
| P05/P06 | P7-01, P7-02, P7-05 | Earned, in progress, hidden and accessible detail |
| P07/P08 | P7-03–P7-05 | Eligibility, joining/leaving, excluded actions, opt-in visibility, expired invite |
| P09 | P3-02, P5-02, P7-04 | Explicit preview, redaction, cancel and platform share sheet |
| P11/G07 | P8-07 | Observed versus estimated, model unavailable and reviewed content |
| G01/G04–G06 | P1-03, P7-03, P8-04 | Discovery, search empty states, transcript and retired/downloaded content |
| G02/G03/G08 | P8-01–P8-03, P8-06 | Editable context, optional review, consent, stale proposal and keep/change/stop |
| S02/S10/S11 | P1-03, P1-05, P3-01, P8-01 | Display preferences, accessibility, voluntary non-fasting and active-draft resolution |
| S04/S15 | P2-03, P2-04, P4-03–P4-05 | Permission unknown, stale sources, local/queued/acknowledged, conflict and reconnect |
| S06 | P2-04, P2-05 | Preview, scoped confirmation, offline pending/failed export/reset/deletion and receipt |
| S08/S09/S14 | P6-03, P8-03, P8-04, P10-04 | Support, provenance, version, coverage and correction path |
| S12/S13 | R04/R09 candidates | Scope, provenance, preview, validation and explicit approval |
| W01–W06/E03 | P9-02, P9-05 | Locked/unpaired, stale, offline queue, safe End and reconciliation |
| E01/E02/E04/E05 | P9-01, P9-03, P9-05 | Redacted first paint, authorized actions, availability and deep-link return |

## Security boundaries

| Flow | Enforcement point | Failure visible to the user | Evidence owner |
| --- | --- | --- | --- |
| Guest → domain command → device store → local views | Protect database, sidecars, photos and scratch files. Keep credentials in device-only Keychain and sensitive app stores out of backups. | Locked store and unsaved write; local-only status | P1-06/P2-01, SEC-001–007, ST-01–04 |
| Phone → identity → gateway → Postgres/private storage | Separate grants, verified identity, ownership/RLS, generation, revision, current-session checks and deletion fences | Consent declined, pending sync, current-authorized conflict or account unavailable | P2-02–P2-05, SEC-008–017/026–029, ST-05–12/19–20 |
| Phone → purpose consent → media/AI gateway → vendor → reviewed draft | Minimize and expire inputs. Validate output and keep record changes under user confirmation. | Processing destination, cancel/withdraw, uncertain result and manual fallback | P5-03/P5-05/P8-03/P8-06, SEC-017/020–025/035, ST-13/15–18/23 |
| HealthKit or partner → import → optional remote sync | Granular authorization, per-source provenance and separate processing/transfer grants | No data vs unknown grant, disconnect, last successful import and manual entry | P4-03–P4-05, SEC-018–019, ST-14 |
| User → preview → selected social audience | Share the chosen projection. Enforce membership and revocation on each read. | Audience and scope preview, expired invite or withdrawn access | P7-04/P7-05, SEC-030, ST-21 |
| Phone → notification/widget/Watch/intents | Minimal redacted projection, phone-authoritative commands, and stale/identity rules | Generic locked display, pending or unavailable state, safe End for the identified active session | P3-04/P9-01–P9-05, SEC-007/031, ST-04 |
| Signed build and production operations | Versioned dependencies, secrets management, archive/signature/disclosures, vendor evidence, erasure-preserving restore and incident handling | Accurate App Store disclosures, in-app account deletion and support | P1-06/P10-02/P10-04/P10-05, SEC-032–038, ST-22–25 |

The planned server performs authorized processing on synced data. End-to-end encryption is a separate open design question. The release claim must follow the actual deployment and data flows. [Security and privacy](security-and-privacy.md#p0-decisions-the-release-owner-must-resolve)

## Gaps to close

| Priority | Kind | Finding and proposed owner | Closure evidence |
| --- | --- | --- | --- |
| Before P1 | Evidence missing | The hosted Apple toolchain guard and synthetic simulator build passed. P0-05/P0-06 still need remaining license triage, simulator accessibility, moderated study findings and whole-phase mutation evidence. | Native study results on named configurations, dependency and participant evidence, and the accepted mixed mutation report |
| Before affected tickets close | Traceability missing | DESIGN + QA. Screen IDs and important states lack machine-readable links to requirement, owning package and QA evidence. Q-VIS-01 and accessibility cases concentrate full verification in P10. | Add screen/state IDs and relevant visual/a11y case links to owning briefs for P1–P9. Preserve final review and link results per build. |
| Before P1/P8/P9 UI handoffs | Screen-state gaps | Give Global Add, fasting education/unavailable, and optional app lock named state entries. Expand Watch and extension state specs by supported family. | Capture native focus/return, cancelled authentication, stale or disabled controls, privacy and accessible End. Verify on compact and paired simulators where applicable. Run signed paired hardware coverage at P10-03. |
| Before SG1 local study | Mapped, evidence missing | P2-01 now contributes to device storage and backup checks. P1-03 owns app-switcher presentation. App-lock recovery and behavior during active recording/mirroring still need a specific design decision. | Exercise locked-device, sidecar/temp and backup checks against a synthetic store. Verify background/resume, VoiceOver privacy, and a clear route back to End after unlock. A failed write stays unsaved. Review OS availability before choosing an active-capture treatment. |
| Before SG2 cloud | UI and evidence missing | P2-04 now contributes to export, clear/reset/delete and consent withdrawal controls. S06 needs individual approval and receipt states. | Trace confirmation, cancellation, pending, failure and completion per operation. Test restore suppression and confirm that share/export files, thumbnails and metadata match the preview after scope or identity changes. |
| Before SG4 integrations | Partner case missing | Adapter-level ownership is now linked in P4-03/P4-04, with review in P4-05. ST-14 covers HealthKit. | Add a distinct partner grant/disconnect/refresh-revocation scenario for approved providers. |
| Before SG3 AI and SG4 sharing | UX and end-to-end evidence missing | P5-03, P8-03 and P7-04 now contribute to their security cases. Photo selection permission and consent to send it to a named cloud recipient need separate visible states. | Trace revoke during upload/response, data expiry and stale membership cleanup through server result and native UI. Preserve the draft and manual/offline use. Verify the preview against the sent share payload and confirm that withdrawal stops remote retries. |
| Before signed beta or public release | Build evidence gap | SEC-033/038 already specify privacy manifests and disclosure accuracy. P1-06/P9-05/P10-04 need a concrete signed phone/Watch/widget bundle evidence map. | Inventory permission strings, each applicable bundle manifest and required-reason usage, entitlements, SDK privacy/signature metadata and observed network behavior for the shipped archive. Reconcile labels and account-deletion access. [Apple privacy manifests](https://developer.apple.com/documentation/bundleresources/privacy-manifest-files) · [Required-reason APIs](https://developer.apple.com/documentation/bundleresources/describing-use-of-required-reason-api) · [Apple account deletion](https://developer.apple.com/help/app-review/guideline-reference/5-1-1-account-deletion/) |

Registry updates record bounded contributions. Full-case state remains in the canonical registry. [Verification ownership](agent-workflow.md#verification-levels)

The map passed coverage checks for all registered screen IDs. Headless Chrome exercised all phase journeys, view switching and all 63 security items at 320px. The plan validator and all 135 repository script regressions passed. Product acceptance still depends on the native, service and external evidence shown above.
