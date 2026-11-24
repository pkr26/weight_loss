# Task Handoff: P0-06 native flow checks

## Identity and result

- Task/work package: P0-06-native-flow-checks / P0-06.
- Owner: `/root/security_review`; independent reviewer: LEAD `/root`.
- Result: native UI test source prepared; parser/format checks only. **All8 authored native tests are not_run.** No native acceptance or phase completion.
- Baseline: frozen43-scenario compiled model/persistence manifest; generated project already includes this UI-test source. No Git commit/native build.
- Traceability: P0-NAV-03/04/05/06; contributes prospective Q-UX-01/Q-PLAN-03/Q-COACH-01/03/Q-ONB-05/Q-DATA-09 checks. No full QA scenario is passed.

## Changes

Preserved the3 existing route/Add/hidden-Meds smoke checks in [NavigationStudyUITests.swift](../../Prototypes/Navigation/NativeUITests/NavigationStudyUITests.swift). Added5 source-level task checks:

1. Explicit disruption review, cancelled edit retention, changed-context rejection and decline without applied routine.
2. Accepted choice remains future-effective, reaches all3 synthetic summaries only at that day, and expired preview cannot apply; fixed history labels remain inspectable.
3. On-device return dismissal confirms storage before changing tab and before actual `terminate()`/`launch()`; a restored receipt suppresses the card without enabling Meds.
4. Preference cancel preserves a typed synthetic draft; confirmed non-fasting and return-to-fasting with unknown eligibility do not grant prompts; sample End interrupts a pending preference review and retains the draft.
5. Missing versus explicit zero, queued versus acknowledged, explanation-only recovery and unavailable permission/value truth.

New cases reset the study identity/receipt through the visible UI before and after execution. Cleanup failure records an assertion. No private launch argument, file access, receipt seeding, production bypass or synthetic participant is used. Helpers bound existence/predicate waits and scrolling and query actual accessibility IDs/visible original fixture labels. The native picker/DisclosureGroup mapping and scrolling behavior still need runtime verification; source preparation cannot prove their accessibility or reliability.

## Verification evidence

Evidence is under `evidence/P0-06-native-flow-checks/`.

| Check | Environment | Actual result | Evidence |
| --- | --- | --- | --- |
| `swiftc -frontend -parse` UI-test source | Current Swift6.4 CLI parser | Exit0, syntax only | `parse.txt` |
| Pinned SwiftFormat0.64.7 lint | Owned UI-test file only | Actual result retained | `format-lint.txt` |
| Source selector/requirement/freeze cross-check | Frozen UI/model/receipt source and new test methods |8 authored cases,5 new task flows; IDs grounded in actual UI source; compiled source freeze retained | `prepared-cases.json` |
| `python3 scripts/validate_plan.py` | Current documentation structure | Actual result retained | `plan-validation.txt` |
| XCTest/iOS/UI/native process/VoiceOver execution | Full Xcode/test SDK/runtime unavailable | **NOT_RUN**; no semantic compile or assertion execution | `prepared-cases.json` |

## Remaining risks and blockers

Native semantic build and actual UI/keyboard/focus/picker/DisclosureGroup/relaunch/process/file-protection/accessibility/user findings remain unverified. Long scrollable study examples may require native selector/scroll refinements; bounded waits fail explicitly. These planned checks do not replace VoiceOver or representative-user sessions, current tab-order evidence or the complete native protocol.

The concurrent136-point mutation campaign uses the separately frozen compiled model/persistence/CLI scope. This UI-test source is outside that runnable host scope; no host score can establish UI mutant activation/native acceptance. P0 and later-phase gates remain unchanged.

## Integration and recovery

Only UI-test source, task/handoff and evidence changed. Model, Package.swift, CLI suite/runner/wrapper, UI source and generated project remain untouched by this subtask; hashes are cross-checked against the frozen manifest. No production schema/migration or domain mutation exists. Native receipt cleanup is an explicit study-only reset; its failures must stay visible and are never treated as successful reset.

## Next task

Root independently reviews these prepared native checks. After restoring compatible full Xcode/test SDK/runtime, run the dedicated `NavigationStudy` UI-test scheme on an explicitly recorded iOS configuration, preserve actual assertions/artifacts and fix any native selector/layout defects. Complete the16-case protocol and user/a11y study separately. Do not set NAV03–06 or any product requirement passed from parser/source checks.
