# P1-05 guest welcome: independent simulator test

**Verdict: GREEN for the bounded welcome/routing component.** Tester: `/root/tester_resume`, independently from the implementation and source reviewer. Tested November 30, 2026, using Xcode 27.2 (27B52), iOS 27.2 simulator, and a newly created iPhone 17e simulator. The simulator was shut down and deleted after the test; no existing simulator was deleted. The source was copied to a separate scratch directory before execution. The final workspace hashes matched both the copy and the independently reviewed revision.

- A clean `xcodebuild ... clean test` of scheme `FastingApp` passed **5/5** UI tests without retries. These covered welcome copy, the explicit guest action, transition to Today, process relaunch, largest accessibility text and a scroll to the action, plus tab/Meds navigation and unavailable-preference regressions. The Meds tests use a DEBUG-only synthetic preference store; they do not prove physical protected-file behavior. See [xcresult summary](independent-xcresult-summary.json). The full result bundle is `/tmp/p1-guest-resume/UI.xcresult` and build log is `/tmp/p1-guest-resume/ui.log` on this host.
- In addition to the suite, the app was uninstalled and reinstalled on the fresh disposable simulator and launched with **no reset or other launch environment**. The [clean-install screenshot](screenshots/clean-install.png) showed the welcome; the app Preferences directory was empty before the guest action. After the UI suite's guest-continuation/relaunch path, the app preference file contained only `welcomeAcknowledged.v1 = true`.
- Separate actual system-appearance captures show [light](screenshots/light.png), [dark](screenshots/dark.png), and [dark with the largest accessibility text](screenshots/dark-large.png). The initial large-text view is scrollable; the UI test scrolled to and activated Continue. Raw PNG pixels matched the documented light background/accent `#F4F5EE`/`#285B40` and dark `#14201A`/`#C6E2AB`; fully rendered text colors also matched their semantic tokens. Independent sRGB calculations for the used primary, secondary, and button pairs gave light **10.945, 5.183, 7.893:1**, and dark **14.863, 9.103, 9.798:1** respectively. These are sampled colors on this simulator, not full accessibility certification.
- A separate clean Release iOS-simulator build passed. Searching its app executable with `strings` found no `FASTING_UI_TEST_RESET_WELCOME`, synthetic preference-store environment key, or synthetic-store class name. The Debug build's generated `FastingApp.stringsdata` contained all five static welcome strings. This confirms extraction, not availability or correctness of translated content.
- UI and Release builds emitted five Xcode App Intents metadata-extraction warnings in total because the targets do not depend on AppIntents; no Swift compiler warning was observed in these logs.

Reproducible commands (device ID is specific to this disposable run):

```sh
xcrun simctl create 'P1-05 Independent Retest' com.apple.CoreSimulator.SimDeviceType.iPhone-17e com.apple.CoreSimulator.SimRuntime.iOS-27-2
xcodebuild -project FastingApp.xcodeproj -scheme FastingApp -destination 'platform=iOS Simulator,id=1DBE213D-C6ED-4307-BBF4-426A9D84D3AA' -derivedDataPath /tmp/p1-guest-resume/Derived -resultBundlePath /tmp/p1-guest-resume/UI.xcresult -parallel-testing-enabled NO SWIFT_EMIT_LOC_STRINGS=YES CODE_SIGNING_ALLOWED=NO clean test
xcodebuild -project FastingApp.xcodeproj -scheme FastingApp -configuration Release -destination 'generic/platform=iOS Simulator' -derivedDataPath /tmp/p1-guest-resume/Release CODE_SIGNING_ALLOWED=NO clean build
xcrun xcresulttool get test-results summary --path /tmp/p1-guest-resume/UI.xcresult --format json
```

Light/dark and content size were set with `xcrun simctl ui`; screenshots were captured with `simctl io screenshot`. The app was reinstalled and launched without any `SIMCTL_CHILD_` setting for the clean-install capture. Pixel measurements read PNG raw bytes rather than applying host display-color conversions.

| Frozen file | SHA-256 |
| --- | --- |
| `frontend/Apps/iOS/FastingApp/FastingApp.swift` | `cbd9ee17d7084a5a4f600750c1e1c7b05249cbcebb1de1d270097aa0e6f4e793` |
| `frontend/Apps/iOS/FastingAppUITests/FastingAppLaunchTests.swift` | `1593fb408be792dcf60ca57e750b8baa21b4387a4053ba6506e898a154a9ba3e` |
| `frontend/Apps/iOS/FastingApp/AppShellView.swift` | `a6d9ee2eb6260645252546b78c260a4e48cec8d1f853623a6de57247da977c5c` |
| `frontend/Apps/iOS/FastingApp/MedsPreferenceModel.swift` | `7f7846fb06b8c81f2b17dbcceaf353b48413b5be3730573da051fca26cd655f1` |
| `frontend/Apps/iOS/FastingApp/MedsPreferenceStore.swift` | `b5132eea40761725dfb05fe0c911662541e01ab13026e02cd464f4d5bac573fe` |
| `frontend/project.yml` | `bac4942ea9c8a2d42c8ba65319b0beaf39461e966d106af90cfaabfdff42b0f5` |
| `frontend/FastingApp.xcodeproj/project.pbxproj` | `686c4dc0897d7c006a87c6c4d524b4861b3c101bf4985106a4da3c234d27c16d` |

Physical iPhone and VoiceOver traversal, minimum-supported iOS behavior, real file-protection/backup, complete onboarding, clinical eligibility, consent, data storage and tracking features remain unverified. This is a component test, not completion of P1 or any product requirement.
