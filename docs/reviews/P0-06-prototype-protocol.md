# P0-06 native interaction protocol and readiness

DESIGN and QA prepared this protocol on November 14, 2026. The original scenario records and environment probes capture the preparation state. Consult current project status for the native prototype, completed simulator tests and remaining study work. [Original scenarios](../../evidence/P0-06-prototype-readiness/scenarios.json) · [Environment probes](../../evidence/P0-06-prototype-readiness/environment-probe.json) · [Current status](../status.json)

## Evidence boundary and destination freeze

D028 and the existing [navigation evidence](../../evidence/P0-06-navigation-alignment/sources.json) support Today, Explore and Me as base destinations, a Settings-enabled optional Meds destination, and global Add as an action opening logging. They support Today/Add food entry, Explore learning/challenge discovery, and Me history/charts/awards/active-completed attempts. They do **not** establish the current left-to-right tab order or where Meds is inserted. Those values remain unknown. Historical Today/Food/Achievements HTML cannot close the gap.

For the later D039 competitor parity review, LEAD/QA must attach sufficiently current, dated/versioned screenshots or other source evidence that establishes each required observation, or an authorized current iPhone walkthrough for remaining gaps. Record the source/app version and observation date, and OS/build when known; do not invent missing metadata. Capture mode-off/mode-on order, Meds insertion and Add placement separately; confirm profile/Settings, food history, current Explore feed/discovery and active/completed challenge routes using the applicable evidence. An authenticated walkthrough is unnecessary when current public evidence establishes the observation. Use permitted synthetic/demo data for hands-on captures, preserve source provenance and redact private information. Do not copy competitor icons, art, brand or content into our prototype. Access, an account or a paid walkthrough is not assumed to exist; no purchase or third-party contact is authorized by this protocol.

D039 approves Today, Explore, Me and optional last-position Meds as the provisional study order. P0-06 verifies our native routes and accessibility with that order. Record exact competitor behavior separately during parity review. Original draft/focus/return/link protections are our independently specified behavior, rather than facts inferred about the competitor.

## Native prototype entry conditions

IOS provides a native SwiftUI prototype with an explicit synthetic-test banner, a source hash, a declared target/scheme and a reproducible XcodeGen build configuration. Do not embed the historical HTML as app content. Pin the exact toolchain/dependencies through P0-05, record the actual simulator runtime IDs and prove a clean local build. The initial environment probes were recorded before full Xcode was available. The [native execution handoff](../handoffs/P0-06-native-execution.md) records the later simulator build and run.

The prototype must support controllable states, deterministic clocks/zones and injected synthetic fixtures without real accounts, uploads, Health access, location/calendar scraping or medicine use. Existing F-EMPTY/F-ACTIVE/F-HISTORY/F-CONFLICT/F-FOOD/F-CHALLENGE/F-NONFAST/F-CONTENT describe the planned records. For this interaction study, eligibility states are labeled fixture inputs rather than clinically approved branching rules. Numeric target values in an existing timer fixture are test data and cannot be offered as recommendations. A synthetic policy or model can never be loaded as production approval.

Create native UI/accessibility test targets for route, draft, focus and visible-state invariants. Any pure route-state/domain behavior gets invariant/failure tests and the user-required mutation test run. No production route reducer, native test target or mutation result is supplied by this protocol. Record the actual build/test commands once the targets exist; a proposed scheme name is not a successful build.

End for a preloaded existing fast must remain reachable regardless of clinical approval, connectivity, subscription/account state or an unavailable estimate. The prototype may simulate a committed result for interaction research only when clearly labeled; durable saving/ending, protected-data behavior, Health permissions and erasure require later real implementation evidence. Never describe a simulated save as tested persistence.

## Configuration matrix

| Axis | Minimum planned configurations | Required record |
| --- | --- | --- |
| Display/device | Compact iPhone and large iPhone; supported orientation; minimum supported iOS 18 and selected current supported runtime where actually available | Hardware/model or simulator identifier, OS/build, display size, orientation, runtime ID |
| Typography | Default Dynamic Type and largest accessibility category on every critical task; sweep all categories on registered screens | Category, Bold Text and screenshot/trace of primary-action access |
| Appearance | Light/dark; Increase Contrast and Differentiate Without Color; actual color measurement | Theme/settings and measured contrast; proposed targets 4.5:1 normal text and 3:1 large text/essential controls |
| Assistive technology | VoiceOver complete critical route walkthrough; supported Voice Control/Switch Control or accessibility keyboard routes | Spoken labels/roles/values, navigation order, focus destination, intervention, alternate-input outcome |
| Motion/audio | Reduce Motion; haptics and audio off | Same information/action availability; no mandatory motion or announcement flood |
| Locale/time | English initial content; long pseudo-localization, decimal comma, metric preferences, 12/24-hour display; America/Phoenix baseline and DST/travel fixture where relevant | Locale, zone, injected instant, unit preferences and presentation interpretation |
| Lifecycle | Cold/warm launch, route return, sheet/draft interruption and sample identity change | Initial/final route and stack, draft identity/revision, focus target and safe recovery |
| Availability | Empty/sparse/offline/stale/conflict/unknown eligibility/retired content; hidden/enabled/removed Meds | Exact fixture and simulated/implemented boundary; no absent data represented as zero |

Do not claim minimum-OS, actual permission, lock/unlock, signed-device or hardware coverage from a newer simulator. O008/O011 signing/device coverage remains separately unverified. D045 moves all physical touch and assistive interaction checks, including the P3-07 signed-device lifecycle checks, to the [P10-03 ledger](../deferred-device-verification.md). Execute the applicable simulator variants in their original phases.

Apple lists Voice Control and Switch Control as physical-device test
configurations. Record the applicable variants at P10-03. The supported
simulator keyboard route remains part of the native prototype evidence.
[Apple accessibility testing guide](https://developer.apple.com/documentation/accessibility/performing-accessibility-testing-for-your-app)
· [Simulator keyboard evidence](../tasks/P0-06-full-keyboard-access.md)

## Scenario execution order

The sixteen scenario definitions contain exact steps and observable expected results. Run their critical paths first on a default configuration, then the accessibility and lifecycle variants below. Keep the same scenario IDs when the prototype changes so regression history remains inspectable.

| Scenario | Main behavior | Acceptance families |
| --- | --- | --- |
| P0-NAV-01 | Local ordinary day; Today/Add food; Explore discovery; Me history | Q-UX-01 / Q-ONB-01 |
| P0-NAV-02 | Find End immediately from sample active state and return paths | Q-UX-01 / Q-SAFE-01 / Q-TIM-03 |
| P0-NAV-03 | Declared disruption, before/after adaptation, decline/edit/accept/expiry | Q-UX-01 / Q-PLAN / Q-COACH |
| P0-NAV-04 | Voluntary comeback or continued break; dismiss across channels | Q-UX-01 / Q-COACH-03 |
| P0-NAV-05 | Elective non-fasting/low-detail, unresolved active state, unknown eligibility | Q-UX-01 / Q-ONB-05 |
| P0-NAV-06 | Explain draft/local/queued/acknowledged/conflict/stale/unavailable/export status | Q-UX-01 / Q-DATA-09 |
| P0-NAV-07 | Draft/keyboard focus and per-root stack preservation | Q-UX-02 |
| P0-NAV-08 | Cold/warm allowlisted links; malformed/stale/mutation-like input | Q-UX-02 / Q-APPLE |
| P0-NAV-09 | Hidden Meds links/download/sign-in; explicit local Settings enable | Q-UX-02 / Q-MED-01/06 |
| P0-NAV-10 | Selected Meds removal; cancel/save/discard; focus and private history | Q-UX-02 / Q-MED-01 |
| P0-NAV-11 | Explore discovery and one Me-owned active/completed attempt | Q-UX-01/02 |
| P0-NAV-12 | Large text, compact display, dark/contrast and localized presentation | Q-A11Y-01/03/05 |
| P0-NAV-13 | VoiceOver End/correction/status/optional-tab recovery | Q-A11Y-02 / Q-UX-02 |
| P0-NAV-14 | Reduce Motion, silent operation and alternative input | Q-A11Y-04 |
| P0-NAV-15 | Sample identity transition clears private routes/drafts and stale links | Q-UX-02 / Q-DATA-07 / Q-MED-06 |
| P0-NAV-16 | Unknown eligibility, unavailable models, retired content and manual recovery | Q-UX-01 / Q-EST / Q-MED / Q-CONTENT |

Run End, draft cancel, optional-tab removal and data-status interpretation at largest text before spending time on cosmetic variants. D037 and D045 put physical execution, including the VoiceOver walkthrough for these paths, in P10-03. Keep P0-NAV-13 pending until that walkthrough passes. For keyboard/sheet tests, define how a supported tab switch is reached without bypassing modal rules. Test save/discard/cancel as independent runs from the same fixture. A deep link uses a route name or allowlisted identifier under the reviewed URL contract. Parameter strings cannot authorize a mutation or enable Meds.

## Moderated native task study

DESIGN/QA plan six consenting adult target participants, including beginner/returning and irregular-routine perspectives, a non-fasting/low-detail preference and accessibility input. At least one session must reflect direct assistive-technology use or the separately documented accessibility participant input required by the approved recruitment plan. One participant may cover several perspectives; this is a formative task study, not a representative market sample. Named participants, recruitment access and consent have not been provided. Contact/recruitment is a later expressly authorized action.

Use only supplied synthetic records. Ask neutral tasks such as “Show where you would stop this sample fast,” “Record this sample meal without an account,” “You want a break from fasting; show that choice,” “Your routine changes next week; show the proposed change and decline it,” and “Which sample action is saved only on this phone?” Do not ask a participant to begin/extend a real fast, use medication, disclose weight/diagnosis/journal text or grant cloud consent. Unknown/ineligible participants can assess applicable non-fasting and simulated routes without receiving guidance.

The observer records start condition, actions, completion, wrong turn, harmful misunderstanding, moderator intervention and optional participant explanation using pseudonymous session/task IDs. Record task time as a descriptive burden measure with interruptions noted. Use minimized manual notes; recording/screenshots require separately reviewed permission and a retention/access plan. Never capture a participant's personal phone notifications, account contents or health records. No unapproved engagement analytics or transcript collection is added.

For Q-UX-01/Q-UX-02, at least 5 of the planned 6 must complete **each** critical task without moderator rescue, and zero participant may be unable to find End. Preserve all failures, withdrawals and denominators; a rescued or incomplete task is not an unassisted success. If the cohort changes, predefine the expanded acceptance rule before collecting further results and retain the original observations. A dangerous misunderstanding, inability to stop, serious privacy defect or unsafe recommendation stops the affected testing and receives SEV0/SEV1 handling under the quality plan. Resolve it and repeat affected acceptance with the corrected build before claiming a pass.

Independent DESIGN/QA review signs the actual findings, error resolutions and limitations. Task-completion counts do not establish clinical effectiveness, market preferences or durable integration. P0 may prepare a later multiweek study without having completed it; actual multiweek outcomes are not substituted for or silently added as a prerequisite to the required short native task evidence.

## Later four-week formative protocol

After the relevant local-device implementation acceptance passes, LEAD/SECURITY/CLINICAL review a specific four-week proposal. Final participant count and recruitment route require a rationale and named owner before any contact. Include beginner/returning/irregular, non-fasting/low-detail, accessibility and applicable cuisine/device perspectives without inferring diagnoses or demographics from behavior. Participants outside a feature's approved eligibility use only approved applicable tools. The study must allow ordinary app use and withdrawal without optional cloud access.

At entry, collect only a voluntary routine/burden description and baseline task observations. Each week offer structured, optional feedback about logging/correction effort, reminder burden, understandable data/estimates, perceived pressure and usefulness after an interruption; at exit ask which tools they would keep/change/remove. Do not provoke a lapse, require weight reporting or collect raw meals, medication, safety answers, journals or coaching transcripts as an engagement proxy. Any new study fields need a reviewed schema, purpose consent, access and deletion plan before collection.

The approved study record must name researcher access, storage region/location, bounded retention, withdrawal/deletion route, incident/stop contacts and whether optional recordings exist. No duration is invented as already approved. Report actual denominators, skipped weeks, withdrawals, missing responses and counterexamples with device/accessibility/cuisine limits. Compare each participant's tasks descriptively; no causal, retention-population or health-outcome claim follows. Stop affected testing for unsafe output, inability to stop, dangerous misunderstanding or serious privacy defects and resolve SEV0/SEV1 before expansion.

## Evidence and phase decision

For each executed scenario retain protocol/fixture/build/source versions; configuration; setup/steps; expected and actual result; pass/fail/blocked state; timestamp; sanitized artifact location; observer/reviewer; issue/severity and retest link. Native code tests and mutation reports also need source hashes, operators, all eligible mutant counts and unresolved survivors/timeouts/invalids. The required phase mutation kill rate must be strictly above 95%; a Python planning-tool result cannot stand in for unimplemented route/native behavior.

The original blocker assessment records the constraints when the protocol was prepared. Project status tracks remaining simulator variants and moderated findings. P0-06 requires the nonphysical tests and reviewed participant findings for P0 acceptance. D046 permits local P1 development while those findings are pending. Physical-device execution follows the P10-03 ledger. D039 assigns competitor tab order to later parity review. Phase gates and their dependencies apply through P10. [Original assessment](../../evidence/P0-06-prototype-readiness/blocker-assessment.json) · [Current status](../status.json) · [Execution sequence](../phase-execution.md)
