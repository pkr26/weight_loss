# Task Handoff: P0-06 native navigation prototype source

## Identity and result

- Task/work package: P0-06-native-navigation-prototype / P0-06.
- Owner: `/root/contract_baseline`, IOS prototype engineering; independent reviewer `/root/security_review` records a separate source/model review.
- Result: partial native prototype source and tested pure navigation behavior. Full native prototype acceptance and P0 phase remain blocked.
- Baseline: `evidence/P0-execution/baseline.json`; no Git commit, iOS build or participant study.
- Traceability: preparatory contributions to P0-NAV-01/02/07–11/15/16, Q-UX-01/02 and Q-MED-01/06. Zero full QA cases, product requirements or runtime security controls verified.

## Changes

Added the isolated [prototype](../../Prototypes/Navigation/README.md), its Swift 6 package, Foundation-only typed route/draft/focus model, main-actor SwiftUI host, independent CLI invariant suite, thin XCTest wrapper, planned XCUITest smoke source, XcodeGen configuration and generated prototype-only Xcode project.

The UI requires an explicit provisional review-order choice and labels source order unknown. Today and global Add share a nested synthetic food editor; Explore owns discovery and Me owns history/awards/active-completed challenge routes. Each destination retains its stack. Meds is disabled initially and only explicit Settings controls enable it; hidden links route to Settings without enabling/revealing Meds. Removing selected Meds resolves any active dirty editor and retained Meds draft through save-for-session/discard/cancel, then returns to a visible Today focus target. Multiple relevant drafts resolve separately.

In-memory drafts retain their token/text and initiating path/focus across supported editor minimization and tab return. End is an explicitly labeled navigation task on Today, detail/editor and pending-decision alert; it preserves draft text while clearing a pending navigation intent. It never changes a fasting record. Prototype-only links are allowlisted navigation; query/fragment/private-ID/mutation-like inputs cannot act. Sample identity reset clears private navigation/editor/pending/local-mode state and pasted link input. No account, service, clinical rule, durable record, sensor, upload or final app URL scheme is added.

Independent early review found End blocked by pending navigation, removal overlooking an active food draft, unmapped/offscreen focus targets and retained link input across identity reset. These have source fixes and model regressions where runnable. Native focus, alerts and keyboard behavior still require actual UI/device execution.

## Verification evidence

All filenames below are under `evidence/P0-06-native-navigation-prototype/`.

| Command/review | Environment/fixtures | Actual result | Evidence |
| --- | --- | --- | --- |
| `swift run --package-path Prototypes/Navigation --scratch-path /Users/pradeepreddy/Library/Caches/weight-loss-dev-tools/navigation-study/cli-checks NavigationChecks` | Swift6.4, local macOS27 arm64; pure synthetic routing fixtures | 22 scenarios,80,098 assertions,0 failures, including3,375 bounded three-request combinations | `navigation-checks.txt` |
| `swiftc -frontend -parse` of SwiftUI/host/UI-test sources | CLI parser only | Exit0; syntax parses | `swiftui-source-parse.txt` |
| Verified cached XcodeGen2.46.0 generation | Prototype-local YAML/package/synthetic sources | Project/plist/scheme generated; paths/settings/absence of health/network entitlements structurally checked | `project-generation.txt`, `generated-project-checks.json` |
| Pinned SwiftFormat0.64.7 `--lint --swift-version6` | Prototype sources/checks/test/host/UI-test paths only | Exit0; no formatting changes needed | `format-lint.txt` |
| Attempted macOS SwiftUI package build | Selected CommandLineTools/MacOSX27 SDK | Blocked: SDK declares SwiftUI StateMacro but its plugin is absent | `package-build.txt` |
| Current-source `swiftc -typecheck -swift-version 6` | Same CLT SDK, compiled pure-state module | Blocked by absent SwiftUIMacros plugin | `swiftui-typecheck-blocked.txt` |
| `xcodebuild` of generated iOS simulator scheme | Selected CommandLineTools | Blocked before compilation: tool requires full Xcode | `ios-build-blocked.txt` |
| Attempted Swift Testing/XCTest tests | Same CLT environment | Blocked: TestingMacros unavailable; XCTest module unresolved | `swift-testing-blocked.txt`, `xctest-blocked.txt` |

The CLI suite uses no test macro/framework, no unchecked sendability and no concurrency suppression. It is separate from the app and exercises the same navigation state. Its actor-isolated runner returns nonzero on an invariant failure. The preserved build warnings identify missing CLT developer-framework search paths; they are not hidden or treated as native compatibility proof.

## Remaining risks and blockers

- Current native base order and conditional Meds insertion still need adequate source evidence/acceptance. Provisional layouts do not supply it.
- Full SwiftUI/iOS build, XCUITest, simulator/device, actual focus/keyboard/VoiceOver/largest-text/light-dark/contrast/reduced-motion behavior and the required participant findings were not run. A parser or generated project is not a running native prototype.
- The pure routing checks passed; **no actual Swift mutation run or kill rate exists**. `mutation-scope.json` names the source scope, missing verified runner/native baseline and required strict-above95% gate. Root's Python mutation score cannot stand in for Swift.
- Ordinary/disrupted/comeback/adaptation/data-status/content/clinical flows in the full protocol remain unavailable. This source deliberately implements only the navigation-study boundary; it cannot close the whole P0-06 package.
- Save-for-session is memory only; no persistence/outbox/timer/record algorithm exists. Ending a sample task does not establish accessible durable stopping in the future app. No source/clinical/provider/device/reviewer gate is resolved by this source.

## Integration and recovery

No store/API/domain schema migration occurs. Production packages/root project/specifications/status were not edited. Build scratch output stays outside the repository; generated project is reproducible from prototype YAML. Open the prototype project only after restoring a compatible full Xcode, run its native targets, record exact runtime/device/build and complete the protocol plus independent review. Keep the synthetic banner and partial-scope labels until real implementations supply evidence.

## Next task

Independent source/model review, then restore native toolchain and select/verify a Swift mutation runner. Run the existing native UX/accessibility protocol with actual source-order evidence and appropriate participants. P1–P8 remain gated by the user's phase order and required phase acceptance/mutation results.
