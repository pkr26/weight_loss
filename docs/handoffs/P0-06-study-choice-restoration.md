# Task Handoff: P0-06 study-choice restoration

## Identity and result

- Task/work package: P0-06-study-choice-restoration / P0-06.
- Owner: `/root/security_review`; independent reviewer: LEAD `/root`.
- Result: implemented study-only receipt storage, presentation guards and UI source;43 compiled CLI scenarios/80,611 assertions pass. Independent review and fresh mutation campaign remain separate. Full native acceptance and P0 remain blocked.
- Baseline: preceding34-scenario flow source; original `NavigationState.swift` remains SHA-256 `e431f3dacf736ae360690cdfb7bcf567da70be3b137a2f5fd0816415921375ca`. No Git commit or successful native build.
- Traceability: P0-NAV-04 relaunch/dismissal source and adapter preparation; contributes to Q-UX-01/Q-COACH-03 without completing their native/participant acceptance. No product record-persistence requirement is completed.

## Changes

The entire stored receipt has exactly three fields: `schemaVersion: 1`, opaque UUID `generation`, and Boolean `returnCardDismissed`. [StudyDismissalReceipt](../../Prototypes/Navigation/Sources/NavigationState/StudyDismissalReceipt.swift) rejects malformed/extra/missing fields, invalid types/UUIDs, and unsupported schema versions. No food/Meds draft, history, experience, eligibility, plan, timer, link, account, health text or consent is stored.

[StudyReceiptStore](../../Prototypes/Navigation/Sources/StudyPersistence/StudyReceiptStore.swift) is an isolated Foundation actor over an injected URL and synchronous Sendable file port. It bounds reads, rejects non-file URLs and non-regular files, and compares a captured opaque file revision before atomic replacement. Reset can absorb a pending dismissal from the same prior generation; a stale command cannot overwrite a different new generation. **Only one actor owns a given private file in a process.** Compare-and-write is serialized within that actor; no cross-actor/process locking or atomic CAS is claimed. Fresh actor instances in reload tests run sequentially.

The file adapter excludes the directory/file from backup, uses private POSIX permissions, and synchronizes the atomic write. The iOS branch requests complete file protection; no iOS protection/backup/device-lock test has run. Foundation atomic replacement and synchronization do not establish universal power-loss durability or any production database guarantee.

[StudyReceiptPresentation](../../Prototypes/Navigation/Sources/StudyPersistence/StudyReceiptPresentation.swift) is pure Sendable state with operation-purpose, token, generation and study-identity checks. Missing is distinct from a confirmed false receipt; corrupt, future, oversize and unavailable states never become verified dismissal/reset values. Pending writes publish no durable success. Cancelled waits become unknown because a write may already have completed. Late loads/saves/resets cannot overwrite a newer UI choice/identity. Explicit reset writes a new false receipt and only confirms after storage success; unreadable/oversize data cannot be silently replaced.

MainActor [UI session integration](../../Prototypes/Navigation/Sources/NavigationUI/NavigationStudyView.swift) launches IO asynchronously. Sample End, ordinary navigation and drafts remain available during loads/errors. In-memory identity clearing happens immediately, while receipt reset stays pending or unconfirmed if IO fails. [StudyFlowView](../../Prototypes/Navigation/Sources/NavigationUI/StudyFlowView.swift) distinguishes on-device dismissal, session-only choices, restored receipt, save/reset pending, cancellation-unknown and reload/recovery. Other synthetic preferences remain ephemeral. The `StudyPersistence` package product is integrated by root into the prototype XcodeGen/project files.

The CLI suite/runner and XCTest wrapper now support async checks. The provisional-layout test retains exact Meds position and count expectations but checks index availability before subscripting. The prior frozen57 campaign remains unchanged:56 assertion kills/57 =98.245614% numerically above95%, plus1 runtime crash that is not counted as a kill or excluded. Its raw100% is rejected. This changed harness/new source requires a new full mutation run.

## Verification evidence

All task evidence is under `evidence/P0-06-study-choice-restoration/`; exact source/check/package hashes are in `source-hashes.json`.

| Command or review | Environment and fixtures | Actual result | Evidence |
| --- | --- | --- | --- |
| `swift run --package-path Prototypes/Navigation --scratch-path /Users/pradeepreddy/Library/Caches/weight-loss-dev-tools/navigation-study/restoration NavigationChecks` | Swift6.4/CLT/macOS27 arm64; same router/flow source plus actual Foundation file adapter and9 receipt scenarios |43 scenarios,80,611 assertions,0 failures; original34 scenarios retained | `navigation-checks.txt`, `implementation-checks.json` |
| Real temporary file reload through a fresh store | Synthetic UUID/Boolean only; unique test directories removed afterward | Exact3 persisted keys, restored dismissal, backup-excluded directory/file and0600 file mode observed | Same CLI evidence |
| Failure/lifecycle checks | Malformed/future/version0/extra/missing/type/UUID/oversize/non-file/unreadable; injected pre-write and post-write errors | Unknown remains unknown; actual post-write error reload confirms the receipt without pretending rollback | Same CLI evidence |
| Stale/reset/cancellation checks | Both pending-save/reset orders on the same actor; sequential fresh stores; pure operation-token completions | Old save/reset cannot overwrite new generation; late/incorrect completions ignored; cancelled write leaves file absent; cancellation after completed write requires truthful reload | Same CLI evidence |
| Current UI parser and pinned SwiftFormat0.64.7 lint | Both UI files;11 owned source/check/manifest files | Exit0 syntax parse;0/11 files require formatting | `ui-parse.txt`, `format-lint.txt` |
| Current-source semantic SwiftUI typecheck | Actual compiled NavigationState/StudyPersistence modules; selected CLT SDK | Exit1, missing SwiftUIMacros StateMacro and follow-on state/binding diagnostics; no semantic native pass | `ui-typecheck-blocked.txt` |
| Plan validation | Final task/handoff and current shared plan | Actual result in retained log | `plan-validation.txt` |
| Independent source/project review and current mutation campaign | Frozen manifest, full current compiled source subset | Separate owner results pending; no old score adopted | Root/contract evidence |

## Remaining risks and blockers

- P0-NAV-04 now has real file-adapter fresh-instance reload evidence for its UI dismissal receipt, but actual iOS process relaunch/tab interaction, native build/UI/focus/VoiceOver/large-text/dark/contrast/motion and participant study remain `not_run`. This source task does not set NAV04 or any complete protocol case to passed.
- Native file protection, lock/unlock/backup extraction, low-storage/crash behavior and actual UI/IO cancellation integration remain unverified. macOS file checks cannot establish those iOS properties.
- Unknown/corrupt/future data is displayed honestly. Explicit reset may replace bounded corrupt/future study-only bytes; unreadable/oversized state remains unavailable and reset is unconfirmed. No destructive implicit recovery/migration occurs.
- A single actor per private URL is a required integration invariant. This is not shared-container, multi-process or production record storage. Other synthetic sample choices/drafts are intentionally not restored.
- Current exact competitor base order/conditional Meds insertion, independent native/participant findings, and complete current-source strict-above95% mutation acceptance remain open. New sources and async harness invalidate reuse of the older57/router-only score. Python scores do not cover Swift.

## Integration and recovery

Changed/new paths: new receipt DTO, `Sources/StudyPersistence/`, `Package.swift`, CLI suite/helper/runner and XCTest wrapper, both UI files, task/handoff/evidence. Original router and flow model are unchanged from their preceding frozen hashes. Root owns XcodeGen/project regeneration and shared status. Old mutation copies/reports remain untouched.

The receipt is prototype-local UI state under application support `NavigationStudyOnly/return-card-receipt.json`, excluded from backup. No API/store/domain migration, credentials, cloud recipient, actual health data or production action is introduced. To clear receipt state, use the explicit study identity/reset action and verify storage confirmation; a failed/cancelled wait does not claim removal or rollback. Removing this module/integration leaves no product records or pending domain operations.

## Next task

Root independently reviews this source and generated project; contract_baseline runs repaired Muter over all5 current compiled model/persistence files with the frozen43-scenario async CLI. Retain all survivors/invalid/runtime outcomes and require a clean strict-above95% result for the declared scope. Complete actual native/process/accessibility/user tests when compatible resources exist. P0 remains the active phase; P1–P8 do not advance on these component checks.
