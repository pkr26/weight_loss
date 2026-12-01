# Independent test: P3-02 running timer view

**Verdict: GREEN for the standalone synthetic presentation component only.** Independent source review was GREEN before this run. The physical-device VoiceOver walkthrough remains deferred and no P2/P3 phase gate or end-to-end application flow is verified by this result.

## Frozen candidate

SHA-256 values were rechecked against the reviewed repository candidate:

- `ProductFeatures/Package.swift`: `9e5d04730160f058558d25f471df452d4546c7e86bc7f2a495a8368e70526699`
- `RunningTimerPresentation.swift`: `a6ddd03bdf37961e58c1fc910c9de756b5649497295819bec578236548f41b90`
- `RunningTimerView.swift`: `67571dfb85de47bcff4d0a1369ff310729308dd0be261209e94df63c7ae6237d`
- English resource: `c7bebb4d139500d026655368a677e51c3a47d12335f3356d776bb97b6e0dae14`
- Implementer presentation tests: `737accac6a445158b8e57ba5f604f91bf97edffce46059e745708a43cad25c39`
- Package README: `4c03d23d93d741780725e021128de26852a9dfe3dd73abe13ca558a6ad1546ed`

## Independent execution

- A separate SwiftUI test host and XCUITest suite ran on an iPhone 17e iOS 27.2 simulator. Seven UI tests passed, covering elapsed, remaining, one millisecond before target, target reached, reached with zero remaining, no target, review required, French duration locale, and an unchanged supplied projection. Each applicable state checked that no End callback occurred automatically, then actually tapped the visible End button and observed one callback; the button was hittable and at least 44 points in each dimension. Dark mode and accessibility size 5 were exercised across running, reached, no-target, and review states.
- The accessibility hierarchy exposes a labeled duration and fully expressed value (for example `Elapsed`, `1 hour, 30 minutes`; near target `Remaining`, `1 second`; French locale `1 heure et 30 minutes`). Product labels currently have English resources only; French units use Foundation locale formatting. This is not a claim of a fully localized French UI or a VoiceOver walkthrough.
- Host Swift package tests passed 9/9 and iOS simulator package tests passed 9/9, including four independently authored tests for rounding, zero units, no target, locale formatting, and reached versus elapsed representation. Synthetic values only were used.
- A second focused simulator test passed after changing the simulator's **actual** `com.apple.Accessibility` `ReduceMotionEnabled` preference to true. A SwiftUI environment probe read `on`; the large dark review state was rendered and End was tapped successfully. The reviewed view contains no animation. The first UI suite's test name mentions reduced motion, but its environment probe reported `off` and that run is not counted as enabled-setting coverage.
- Opaque color-token sRGB contrast arithmetic yielded light foreground/background 10.945, primary/surface 12.008, secondary/surface 5.686, and action 7.893; corresponding dark ratios were 14.863, 12.735, 7.800, and 9.798. These calculations are for declared tokens, not a full screen-reader, raster, or device accessibility certification.

## Rendered inspection and harness notes

Inspected retained screenshots of light elapsed, dark accessibility-size remaining/reached/review, and the focused dark accessibility-size review under system Reduce Motion. The supplied state and End button were readable in the inspected normal-size example. The original test-only diagnostic header grew at accessibility size and restricted the visible card viewport; the product's scrollable review content and End callback remained accessible, but this artificial header was not representative of a normal host. A second run constrained only the diagnostic header; the complete review message and End button were visible. Its header reports accessibility size `off` because that **header alone** is constrained to `.large`; the product still receives `.accessibility5`, visibly rendered in the screenshot. The initial run independently verified the environment size probe as `on` before constraining the header.

An initial independent harness failed to compile because the harness tried to write the read-only SwiftUI Reduce Motion environment property. It was corrected without changing product code; the original diagnostic is retained as `independent-test-artifacts/ui-build-fail.log` and its `.xcresult` remains at `/tmp/wl-running-timer-independent.KlkaLH/ui-build-fail.xcresult`. The successful suite did not use a synthetic Reduce Motion environment override. Independent harness sources, result summaries, logs, accessibility trees, token arithmetic, and representative screenshots are retained in `independent-test-artifacts/`. Probe text visible above the product in screenshots is test-only and is not part of the app.

The dedicated simulator was shut down and deleted after all tests exited. The component does not integrate navigation, persistence, eligibility, clock recovery, live fast lifecycle, or actual data. Physical-device VoiceOver, complete localization, other device sizes and orientations, and integrated user-flow accessibility remain to be tested.
