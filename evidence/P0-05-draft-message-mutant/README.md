# Native draft-resolution message mutation probe

This diagnostic targets the previously surviving native campaign mutant `mut_69668ca0fd4a462f`, which changes only the `DraftResolutionPrompt` message condition from `pendingDraft == .medication` to `pendingDraft != .medication`. Alert titles and production workspace source are unchanged. The campaign baseline source SHA-256 is `fbc6c18ef6cd97842cd8c27e49431aef8d1b12e51c38983030d425208507cf0b`; the isolated mutant source SHA-256 is `f7ac0dfd4e4e6ec91492ce89064e75cb7c0e7b7dcf69e354acef7ce13bc7b02a`, matching the campaign's recorded mutant. The exact one-line patch is in `mutant.diff`. Both copies used identical native UI test source SHA-256 `c6c74fbda83738dffe145f2fa7b6213b1be941d94012430b2042416f5391ca1c`.

The food test opens a genuine food draft and requests a History link; its alert must present the food-specific storage message and not the Meds message. The Meds test opens a genuine Meds draft and requests mode removal; its alert must present the Meds-specific storage message and not the food message. Both cancel and check retained synthetic draft text.

On the unmodified source both tests passed. The isolated mutant built and both tests failed on the intended visible-message assertions: food showed Meds copy and Meds showed food copy. This is an assertion kill for this single selected mutant in this paired native probe, not a recomputed campaign score. The baseline app binary SHA-256 was `7403526c51d6b517c4e36d518069711d83ae9f3f43c7c9fe8c488dd9deb19ed0`; the mutant binary was `8fb67f09d837c6aaa5a12ded380981e0edb562eced6ad1774ace4afb6e82782c`. The installed simulator executable was checked against the mutant binary after the run, then the baseline app was reinstalled and its installed executable hash matched baseline.

Xcode 27.2 (27B52), iOS 27.2 simulator `059FFE88-F2FF-4200-A1D9-C09D45908C70`. Each isolated copy used the same test command with its own derived-data and result-bundle directories:

```text
xcodebuild test -project NavigationStudy.xcodeproj -scheme NavigationStudy \
  -destination 'platform=iOS Simulator,id=059FFE88-F2FF-4200-A1D9-C09D45908C70' \
  -derivedDataPath <separate-path> -resultBundlePath <separate-path> \
  -only-testing:NavigationStudyUITests/NavigationStudyUITests/testFoodDraftReviewExplainsFoodNavigationAndStorage \
  -only-testing:NavigationStudyUITests/NavigationStudyUITests/testMedicationDraftReviewExplainsMedsRemovalAndStorage \
  -collect-test-diagnostics never
```

Both `.xcresult` bundles, logs and machine-readable summaries are preserved here. The original campaign report remains unchanged, SHA-256 `bfe857c9302687a195ac53f76a5a8d5fef4fe83d40187675a8237372857a633b`. No physical-device, full-campaign or production-app claim follows.
