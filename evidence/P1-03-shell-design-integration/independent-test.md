# Independent test: P1-03 shell design integration

**Result: GREEN for the tested build, navigation, appearance, text-size and sampled control-boundary checks.**  
Date: 2026-11-29. Tester: independent agent `/root/tester`.

The frontend was frozen in a fresh copy; pinned XcodeGen regenerated all files
byte-identically, and the workspace still matched the snapshot after testing.
Snapshot SHA-256:

```text
d07e3d478e4ed490ac156a455fdd2698dfb65c836ab6948f6d4e6f95342adcfe  frontend/Apps/iOS/FastingApp/AppClock.swift
a6d9ee2eb6260645252546b78c260a4e48cec8d1f853623a6de57247da977c5c  frontend/Apps/iOS/FastingApp/AppShellView.swift
c05e5fae0fb9320784503eb3a1b04811f5617dd8adc7fbe9b51982f243835caf  frontend/Apps/iOS/FastingApp/FastingApp.swift
7f7846fb06b8c81f2b17dbcceaf353b48413b5be3730573da051fca26cd655f1  frontend/Apps/iOS/FastingApp/MedsPreferenceModel.swift
b5132eea40761725dfb05fe0c911662541e01ab13026e02cd464f4d5bac573fe  frontend/Apps/iOS/FastingApp/MedsPreferenceStore.swift
087ef856601cf18bd1eebc9550766b017ab56ac346c9c56220423f9282971190  frontend/Apps/iOS/FastingAppUITests/FastingAppLaunchTests.swift
6e36095b315f0b7a38d2ec2b9b1ca45da19d66a07ebdb6e390e72a606959bcd8  frontend/Apps/iOS/FastingWidgets/FastingWidgets.swift
0a559e0e23fe253eec78404f7b79b6596eb6a9e157b9ba26285f047a85a3384c  frontend/Apps/iOS/FastingWidgets/Info.plist
03f8eb1a7ede49962f14a4a632d351003c75d7697aadfd885d36bd6f346b5cd1  frontend/Apps/watchOS/FastingComplications/FastingComplications.swift
0a559e0e23fe253eec78404f7b79b6596eb6a9e157b9ba26285f047a85a3384c  frontend/Apps/watchOS/FastingComplications/Info.plist
1ec811214b862e584dfb5be211e095e8159d8a145f995cf20e9266f1e355b9eb  frontend/Apps/watchOS/FastingWatch/FastingWatchApp.swift
369db344a2e25ae7dfe1f8cc71a3383087a9a08dadf947aa23a021a86016abef  frontend/Apps/watchOS/FastingWatch/WatchWelcomeView.swift
686c4dc0897d7c006a87c6c4d524b4861b3c101bf4985106a4da3c234d27c16d  frontend/FastingApp.xcodeproj/project.pbxproj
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
9aed8ab502757ae9b5cd3e9d983e55fea73c7af6a74c6ddc99f3175e318dbfc5  frontend/Packages/ProductDesign/Package.swift
93fe3450eb685f616f4d98fb1dc3babb37194f08a582625db31a141d43e86f3f  frontend/Packages/ProductDesign/Sources/DesignSystem/DesignColor.swift
6fa2d48b5785c659bb8cc52c3925534b987129a2623ba40742220c7ff735a2c4  frontend/Packages/ProductDesign/Sources/DesignSystem/DesignMetrics.swift
e6904bbd8205dc70042f0ab895c31b8fccba05cc6b972ca7f38221866d9fa449  frontend/Packages/ProductDesign/Sources/DesignSystem/DesignPreview.swift
27e00d3cb1215bee9ce4e343ded43efed80431084dbe24835352dd5cd62e749e  frontend/Packages/ProductDesign/Tests/DesignSystemTests/DesignColorTests.swift
512e9122ccf6599baec7d259b86e5c8fd8f24a286072bfa2bf2b2facca786474  frontend/README.md
bac4942ea9c8a2d42c8ba65319b0beaf39461e966d106af90cfaabfdff42b0f5  frontend/project.yml
```

Environment: Xcode 27.2 (27B52), XcodeGen 2.46.0; independently created iPhone
17e simulator, iOS 27.2 build 24B8117, UDID
`8DDB207F-23CC-4D7B-8B7F-B7A4E802A49F`. The device was deleted and confirmed
absent afterward; no other simulator was deleted.

Commands (`$workdir` is a fresh temporary directory):

```sh
rsync -a --exclude '.build' frontend/ "$workdir/snapshot/"
rsync -a --exclude FastingApp.xcodeproj "$workdir/snapshot/" "$workdir/generated/"
rsync -a --exclude FastingApp.xcodeproj "$workdir/snapshot/" "$workdir/probe/"
# Copy the independent UI test saved under final/ into the copied probe's
# Apps/iOS/FastingAppUITests/. Workspace source is not modified.
cd "$workdir/generated"
/Users/tim/Library/Caches/weight-loss-dev-tools/xcodegen/2.46.0/unpacked/xcodegen/bin/xcodegen generate
cd "$workdir/probe"
/Users/tim/Library/Caches/weight-loss-dev-tools/xcodegen/2.46.0/unpacked/xcodegen/bin/xcodegen generate
xcrun simctl create <unique-name> com.apple.CoreSimulator.SimDeviceType.iPhone-17e com.apple.CoreSimulator.SimRuntime.iOS-27-2
xcrun simctl boot "$sim_id"
xcrun simctl bootstatus "$sim_id" -b
cd "$workdir/generated"
xcodebuild -project FastingApp.xcodeproj -scheme FastingApp -destination "platform=iOS Simulator,id=$sim_id" -derivedDataPath "$workdir/UIDerived" -resultBundlePath "$workdir/UI.xcresult" -parallel-testing-enabled NO CODE_SIGNING_ALLOWED=NO clean test
cd "$workdir/probe"
xcodebuild -project FastingApp.xcodeproj -scheme FastingApp -destination "platform=iOS Simulator,id=$sim_id" -derivedDataPath "$workdir/ProbeDerived" CODE_SIGNING_ALLOWED=NO clean build-for-testing
# For each of the six configurations listed below:
xcrun simctl ui "$sim_id" appearance "$appearance"
xcrun simctl ui "$sim_id" content_size "$size"
xcrun simctl ui "$sim_id" increase_contrast "$increase"
xcodebuild -project FastingApp.xcodeproj -scheme FastingApp -destination "platform=iOS Simulator,id=$sim_id" -derivedDataPath "$workdir/ProbeDerived" -resultBundlePath "$workdir/$name.xcresult" -parallel-testing-enabled NO -only-testing:FastingAppUITests/IndependentShellAppearanceTests/testShellInSystemAppearanceAndTextSize CODE_SIGNING_ALLOWED=NO test-without-building
xcrun xcresulttool get test-results summary --path <result.xcresult> --format json
xcrun xcresulttool export attachments --path <result.xcresult> --output-path <output-directory>
xcrun simctl shutdown "$sim_id"
xcrun simctl delete "$sim_id"
```

Results:

- The clean committed UI suite exited 0: 4 tests passed, 0 failed/skipped.
  It covers the provisional Today/Explore/Me order, optional Meds, settings
  state, persistence via the DEBUG synthetic store, selected-Meds removal,
  unavailable/retry behavior and largest-text shell behavior.
- The scratch-only independent probe built cleanly and passed in six separate
  configurations: light/dark at system `large` with Increase Contrast off and
  on, and light/dark at system `accessibility-extra-extra-extra-large` with
  Increase Contrast off. Each run navigated Today, Explore, Me, Settings and
  Meds, checked the placeholder copy was hittable, recorded the native toggle's
  0/1 values and returned to Today after removing the selected Meds tab.
- System appearance and text-size values were set and read back with `simctl`;
  screenshots independently show both actual light and dark renderings. Today
  body text frame height grew from 20.33 to 187.33 points at the largest text
  size, in both appearances. Screenshots show stacked state text at that size.
- Pixel samples of the new control outline against its adjacent form row in
  both On and Off states were 5.686:1 light normal / Increase Contrast
  (#596B5F/#FFFFFF), 9.228:1 dark normal (#B3C3B5/#1C1C1E), and 8.404:1 dark
  Increase Contrast (#B3C3B5/#242426). Visible On/Off text provides a state cue
  beyond color. The prior native OFF track itself remained low contrast in
  standard appearance; its earlier measurements are retained under
  `diagnostic-tint/`, and are not represented as changed by the outline.
- Sampled native selected-tab and Settings-gear colors in normal-size Me
  screenshots yielded 7.310:1 and 7.810:1 in light, 13.214:1 and 10.374:1 in
  dark, respectively. These measurements use sampled pixels and do not cover
  every material, display, OS or state.
- The final XCTest accessibility hierarchy identifies the switch as `Meds tab`
  with native value 0/1. Visual On/Off text appears as child nodes in the XCTest
  debug hierarchy despite the source marking it accessibility-hidden. That
  hierarchy does **not** establish VoiceOver focus order or whether the text is
  spoken twice; a physical-device VoiceOver check remains outstanding.
- Final run summaries, system-settings logs, screenshots, accessibility and
  geometry traces, independent probe source and pixel samplers are in `final/`.
  Earlier failing color observations and screenshots are preserved under
  `diagnostic/` and `diagnostic-tint/`. Six App Intents metadata warnings were
  observed across UI/probe builds for targets without that framework dependency;
  no Swift actor-isolation warning was observed.

Limitations: Simulator-only; no physical VoiceOver traversal, complete Dynamic
Type/accessibility audit, real protected-storage verification, broad security
suite, full P1 acceptance or production release validation. The optional-Meds
persistence flow uses a DEBUG synthetic store and does not prove real device
storage behavior. The baseline tab order remains provisional.
