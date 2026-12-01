# Independent test: P1-03 root navigation and Meds preference

**Result: GREEN for the specified simulator checks, with protected-device behavior still unverified.**  
Date: 2026-11-29. Tester: independent agent `/root/tester`.

A fresh frontend snapshot was copied, generated with pinned XcodeGen and compared
file-by-file with the workspace project. All files matched before testing and the
workspace still matched the snapshot after testing. Exact snapshot SHA-256:

```text
d07e3d478e4ed490ac156a455fdd2698dfb65c836ab6948f6d4e6f95342adcfe  frontend/Apps/iOS/FastingApp/AppClock.swift
6568760073febd9ff798d6fba329de3b91c099f297f847d9b4884f33204c8271  frontend/Apps/iOS/FastingApp/AppShellView.swift
c05e5fae0fb9320784503eb3a1b04811f5617dd8adc7fbe9b51982f243835caf  frontend/Apps/iOS/FastingApp/FastingApp.swift
7f7846fb06b8c81f2b17dbcceaf353b48413b5be3730573da051fca26cd655f1  frontend/Apps/iOS/FastingApp/MedsPreferenceModel.swift
b5132eea40761725dfb05fe0c911662541e01ab13026e02cd464f4d5bac573fe  frontend/Apps/iOS/FastingApp/MedsPreferenceStore.swift
9078908aaafd80c2a169e0986a2b217867da948b91daf40e2133cdbbda4aa575  frontend/Apps/iOS/FastingAppUITests/FastingAppLaunchTests.swift
6e36095b315f0b7a38d2ec2b9b1ca45da19d66a07ebdb6e390e72a606959bcd8  frontend/Apps/iOS/FastingWidgets/FastingWidgets.swift
0a559e0e23fe253eec78404f7b79b6596eb6a9e157b9ba26285f047a85a3384c  frontend/Apps/iOS/FastingWidgets/Info.plist
03f8eb1a7ede49962f14a4a632d351003c75d7697aadfd885d36bd6f346b5cd1  frontend/Apps/watchOS/FastingComplications/FastingComplications.swift
0a559e0e23fe253eec78404f7b79b6596eb6a9e157b9ba26285f047a85a3384c  frontend/Apps/watchOS/FastingComplications/Info.plist
1ec811214b862e584dfb5be211e095e8159d8a145f995cf20e9266f1e355b9eb  frontend/Apps/watchOS/FastingWatch/FastingWatchApp.swift
369db344a2e25ae7dfe1f8cc71a3383087a9a08dadf947aa23a021a86016abef  frontend/Apps/watchOS/FastingWatch/WatchWelcomeView.swift
b0e6d3c445558ae8e162d7de3dcaeec7093c7fcac9a2f25b3bca9055e1dd2c29  frontend/FastingApp.xcodeproj/project.pbxproj
7f3b00b5c3fdb45242d7b87e1e5c4e25d1fa8129a16c94295ecc4e8ea2235c5f  frontend/FastingApp.xcodeproj/project.xcworkspace/contents.xcworkspacedata
2f1f10ce2931c235bda94154016408eeaf2c16b890fe281671784cde32e3f17b  frontend/FastingApp.xcodeproj/xcshareddata/xcschemes/FastingApp.xcscheme
eebd0774016f36c0e370ee8431ac07bc1d778a70e0a0a241f3a7b75a1371f5a7  frontend/FastingApp.xcodeproj/xcshareddata/xcschemes/FastingWatch.xcscheme
45531d6345fb9eb7b6a5fd26ebea63505f3f986b462e138c75b0070a6568737b  frontend/Packages/ProductCore/Package.swift
775b7a61587ddf52242cfcdeaed26932983e034f69fdda614b5153ddff44be6f  frontend/Packages/ProductCore/Sources/DomainTypes/Clock.swift
580ccf3974e8c706684bb3bc1096640a414af3735856449f4a9853e9f1246e6b  frontend/Packages/ProductCore/Sources/DomainTypes/Identifiers.swift
2a1dbf99f6580d652e403f09e06d3a5023b6224a8bc7d1c1db54c753ce071f2f  frontend/Packages/ProductCore/Sources/DomainTypes/Instant.swift
e16bac641f04afc1617079e5484fd95cb3570d439ab014f6dd5db5656d696342  frontend/Packages/ProductCore/Sources/DomainTypes/Quantity.swift
70e406f7e44bfec1d2256a2d7d9fdc1eb9ba0196414651760c26e2bdc0521de3  frontend/Packages/ProductCore/Tests/DomainTypesTests/IdentifierTests.swift
3916a276e07183934e8f0b1db42a45fe3020914c59f0e02a9ad14a91dc631b40  frontend/Packages/ProductCore/Tests/DomainTypesTests/InstantTests.swift
958b40e27902b87b30a0c8c52de4131abde885760d963f72f2809d96c2ce1b3d  frontend/Packages/ProductCore/Tests/DomainTypesTests/QuantityTests.swift
512e9122ccf6599baec7d259b86e5c8fd8f24a286072bfa2bf2b2facca786474  frontend/README.md
10023b4bae164607ed29ec3a1e07f29d5c80c08ad20142ee089896f89d2a7f1b  frontend/project.yml
```

Environment: Xcode 27.2 (27B52), XcodeGen 2.46.0; independently created iPhone
17e simulator, iOS 27.2 build 24B8117, UDID
`6F4E0500-CD69-4C40-B7B3-6C87D6960E5C`. The simulator was deleted successfully
and confirmed absent from the device list; no other simulator was deleted.

Commands (`$workdir` is a fresh temporary directory):

```sh
rsync -a --exclude '.build' frontend/ "$workdir/snapshot/"
rsync -a --exclude FastingApp.xcodeproj "$workdir/snapshot/" "$workdir/generated/"
rsync -a --exclude FastingApp.xcodeproj "$workdir/snapshot/" "$workdir/harness/"
# The harness copy additionally receives harness-project.yml as project.yml and
# IndependentMedsPreferenceTests.swift in IndependentTests/; app sources remain
# identical to the snapshot. The scheme is not added to the workspace project.
cd "$workdir/generated"
/Users/tim/Library/Caches/weight-loss-dev-tools/xcodegen/2.46.0/unpacked/xcodegen/bin/xcodegen generate
cd "$workdir/harness"
/Users/tim/Library/Caches/weight-loss-dev-tools/xcodegen/2.46.0/unpacked/xcodegen/bin/xcodegen generate
xcrun simctl create <unique-name> com.apple.CoreSimulator.SimDeviceType.iPhone-17e com.apple.CoreSimulator.SimRuntime.iOS-27-2
xcrun simctl boot "$sim_id"
xcrun simctl bootstatus "$sim_id" -b
xcodebuild -project FastingApp.xcodeproj -scheme IndependentMeds -destination "platform=iOS Simulator,id=$sim_id" -derivedDataPath "$workdir/HarnessDerived" -resultBundlePath "$workdir/Harness.xcresult" -parallel-testing-enabled NO CODE_SIGNING_ALLOWED=NO clean test
cd "$workdir/generated"
xcodebuild -project FastingApp.xcodeproj -scheme FastingApp -destination "platform=iOS Simulator,id=$sim_id" -derivedDataPath "$workdir/UIDerived" -resultBundlePath "$workdir/UI.xcresult" -parallel-testing-enabled NO CODE_SIGNING_ALLOWED=NO clean test
xcrun xcresulttool get test-results summary --path <result.xcresult> --format json
xcrun xcresulttool export attachments --path "$workdir/UI.xcresult" --output-path "$workdir/attachments"
xcrun simctl shutdown "$sim_id"
xcrun simctl delete "$sim_id"
xcodebuild -project FastingApp.xcodeproj -scheme FastingApp -configuration Release -destination 'generic/platform=iOS Simulator' -derivedDataPath "$workdir/ReleaseDerived" CODE_SIGNING_ALLOWED=NO clean build
strings "$workdir/ReleaseDerived/Build/Products/Release-iphonesimulator/FastingApp.app/FastingApp" | rg 'FASTING_UI_TEST_PREFERENCE_STORE|SyntheticMedsUITests|synthetic-mode.txt'
```

Results:

- UI suite exited 0: 3 tests passed, 0 failed/skipped. Tests checked Today,
  provisional Today/Explore/Me order and optional Meds placement, Me Settings
  stack preservation when switching tabs, toggle value, preference restoration
  after relaunch, selected Meds removal returning Today, and the unavailable
  state with retry. The navigation/persistence case intentionally uses the
  **DEBUG synthetic preference store**, not the real protected store.
- Independent, scratch-only iOS unit harness exited 0: 6 passed, 0 failed or
  skipped. It exercises strict default-store fail-closed behavior when this
  simulator reports no protection metadata, fake model read/write failures,
  and, with a **DEBUG-injected protection verifier**, real file staging,
  replacement, persistence across new instances, corrupt/unsupported/oversized
  rejection, backup-exclusion flags, permissions, and preservation of a
  committed record after an injected staged-write verification failure.
  This injected-verifier result is not proof of protected storage on a device.
- UI and harness xcresult summaries, complete independent harness source,
  scratch project spec, screenshot and switch geometry/hierarchy trace are
  stored alongside this report. Visual inspection of the screenshot confirmed
  the Settings screen, off switch and Today/Explore/Me tab bar; the trace shows
  switch row `(16,153,358,52)`, actual switch `(293,165,63,28)`, and tap
  `(338.2,179)`, inside the switch.
- Clean generic iOS simulator Release build exited 0. The tested synthetic-store
  environment variable, cache directory and file-name strings were absent from
  its app executable. This static string check complements, but does not by
  itself prove, every possible absence of test-only code.
- No Swift actor-isolation warnings appeared in either test build. Six App
  Intents metadata warnings across the two test builds and two in the Release
  build state that metadata extraction was skipped for targets without that
  dependency.

The simulator returns no file-protection attribute even after requesting
`.complete`; the strict store therefore fails closed in this environment.
Actual file-protection enforcement while an iPhone is locked/unlocked, real
protected-store persistence and device restore/backup behavior remain untested.
This test is not full P1 or P0, security-suite, VoiceOver, or production release
acceptance evidence. Tab order remains the user's approved provisional order.
