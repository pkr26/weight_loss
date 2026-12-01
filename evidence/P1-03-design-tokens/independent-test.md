# Independent test: P1-03 design tokens and typography

**Result: GREEN for documented token matching, checked contrast pairings, clean builds, and the tested simulator fixture.**  
Date: 2026-11-29. Tester: independent agent `/root/tester`.

The ProductDesign package and relevant design document were frozen in a fresh
copy. Source and document still matched workspace after testing. Snapshot SHA-256:

```text
9aed8ab502757ae9b5cd3e9d983e55fea73c7af6a74c6ddc99f3175e318dbfc5  frontend/Packages/ProductDesign/Package.swift
93fe3450eb685f616f4d98fb1dc3babb37194f08a582625db31a141d43e86f3f  frontend/Packages/ProductDesign/Sources/DesignSystem/DesignColor.swift
6fa2d48b5785c659bb8cc52c3925534b987129a2623ba40742220c7ff735a2c4  frontend/Packages/ProductDesign/Sources/DesignSystem/DesignMetrics.swift
e6904bbd8205dc70042f0ab895c31b8fccba05cc6b972ca7f38221866d9fa449  frontend/Packages/ProductDesign/Sources/DesignSystem/DesignPreview.swift
27e00d3cb1215bee9ce4e343ded43efed80431084dbe24835352dd5cd62e749e  frontend/Packages/ProductDesign/Tests/DesignSystemTests/DesignColorTests.swift
7130af052875d27fa932cf73a8b1b9d3656e6b003c95415731a4926760fe26a4  docs/product-and-design.md
```

Environment: Xcode 27.2 (27B52), Apple Swift 6.4.2, XcodeGen 2.46.0, macOS host;
a disposable iPhone 17e simulator on iOS 27.2 build 24B8117,
UDID `7EFC6B2E-D691-498E-B4BA-08D6C87EE097`. The device was deleted and
confirmed absent afterward; no other simulator was deleted.

Commands (`$workdir` is a fresh temporary directory):

```sh
rsync -a --exclude '.build' frontend/Packages/ProductDesign/ "$workdir/ProductDesign/"
cp docs/product-and-design.md "$workdir/docs/"
# Copy contrast.py beside this report into $workdir and adjust its root path.
python3 "$workdir/contrast.py"
cd "$workdir/ProductDesign"
swift test --scratch-path "$workdir/swiftbuild"
xcodebuild -scheme ProductDesign -destination 'generic/platform=iOS Simulator' -derivedDataPath "$workdir/IOSDerived" CODE_SIGNING_ALLOWED=NO clean build
xcodebuild -scheme ProductDesign -destination 'generic/platform=watchOS Simulator' -derivedDataPath "$workdir/WatchDerived" CODE_SIGNING_ALLOWED=NO clean build
# Build the scratch fixture using the saved project.yml, FixtureApp.swift and
# FixtureUITests.swift, plus an exact copy of the package's DesignPreview.swift
# prefixed with `import DesignSystem`. It links the frozen package and leaves
# workspace sources untouched. The fixture sets the appearance and Dynamic Type
# environment values to exercise the actual preview content.
cd "$workdir/Fixture"
/Users/tim/Library/Caches/weight-loss-dev-tools/xcodegen/2.46.0/unpacked/xcodegen/bin/xcodegen generate
xcrun simctl create <unique-name> com.apple.CoreSimulator.SimDeviceType.iPhone-17e com.apple.CoreSimulator.SimRuntime.iOS-27-2
xcrun simctl boot "$sim_id"
xcrun simctl bootstatus "$sim_id" -b
xcodebuild -project DesignFixture.xcodeproj -scheme DesignFixture -destination "platform=iOS Simulator,id=$sim_id" -derivedDataPath "$workdir/FixtureDerived" -resultBundlePath "$workdir/Fixture.xcresult" -parallel-testing-enabled NO CODE_SIGNING_ALLOWED=NO clean test
xcrun xcresulttool get test-results summary --path "$workdir/Fixture.xcresult" --format json
xcrun xcresulttool export attachments --path "$workdir/Fixture.xcresult" --output-path "$workdir/attachments"
xcrun simctl shutdown "$sim_id"
xcrun simctl delete "$sim_id"
# Adjust screenshot paths in sample-pixels.swift then run:
swift "$workdir/sample-pixels.swift"
```

Results:

- Independent Python comparison found all 22 implemented swatches equal the
  11 documented light/dark token pairs. Independent sRGB luminance calculations
  found all 14 text pairings used by the fixture at or above 4.5:1; values are
  retained in `contrast-results.txt`. The lowest is secondary text on the light
  supportive background, 4.7300:1. Calculations assume opaque sRGB swatches;
  decorative tokens are not asserted as text or essential state indicators.
- `swift test` passed all 3 package tests; clean generic iOS and watchOS
  simulator package builds both exited 0. The first exploratory build invocation
  mistakenly used scheme `DesignSystem` and failed because the package scheme is
  named `ProductDesign`; the corrected commands above passed.
- The independent UI test exited 0, 1 test passed, 0 failed/skipped. In both
  appearances, the fixture's body text height grew from 42.33 points at `.large`
  to 249.33 at `.accessibility5`; the final supportive text became hittable by
  scrolling. Four screenshots and geometry traces are saved in `attachments/`;
  visual inspection confirmed the sampled normal and accessibility layouts.
- Raw screenshot RGB samples of the background, surface, accent and supportive
  surface matched the expected token values in both modes. Samples are pixel
  observations of this simulator capture, not a measurement of physical displays.
- UI build emitted two App Intents metadata warnings for targets without that
  framework dependency. No Swift actor-isolation warning was observed.

Limitations: The scratch fixture sets a SwiftUI Dynamic Type environment value;
it does not verify system Settings delivery, VoiceOver, Bold Text, Increase
Contrast, all controls/layouts, physical displays or devices. This is not full
accessibility, complete design system, security, or P1 acceptance evidence.
