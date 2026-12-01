# Native draft-message branch-swap mutation probe

This diagnostic targets the previously surviving native campaign mutant `mut_6aea7c93908bca3b`. It swaps the food and Meds message branches in `DraftResolutionPrompt` without changing the condition or alert titles. The campaign's baseline source SHA-256 is `fbc6c18ef6cd97842cd8c27e49431aef8d1b12e51c38983030d425208507cf0b`; the isolated mutant source SHA-256 is `e1b395e10960b73cb812b4cf9de907d8048c29164364809f420f84a9799e97e2`, exactly matching the campaign. The patch is in `mutant.diff`. The native UI test source SHA-256 is `c6c74fbda83738dffe145f2fa7b6213b1be941d94012430b2042416f5391ca1c`.

The food test opens a genuine food draft and requests a History link; its alert must present the food-specific message and not the Meds message. The Meds test opens a genuine Meds draft and requests mode removal; its alert must present the Meds-specific message and not the food message. Both cancel and check retained synthetic draft text.

The immediately preceding [baseline probe](../P0-05-draft-message-mutant/README.md) used the identical unmodified source and test hashes, same Xcode and simulator, and passed both tests. It is reused here rather than represented as a new baseline run. The separate branch-swap build ran the same tests: both failed on the intended visible-message assertions, with the wrong category's copy present. This is an assertion kill for this one mutant in this paired probe, not a recomputed campaign score.

The mutant binary SHA-256 was `dbb16f1d9ffa9264293d104058800c170200026a65bcbfbe71724f0af6df87aa`; the installed simulator executable matched it after the run. The previous baseline binary was `7403526c51d6b517c4e36d518069711d83ae9f3f43c7c9fe8c488dd9deb19ed0`; it was reinstalled and its installed executable hash verified after this probe.

Xcode 27.2 (27B52), iOS 27.2 simulator `059FFE88-F2FF-4200-A1D9-C09D45908C70`. The mutant copy used:

```text
xcodebuild test -project NavigationStudy.xcodeproj -scheme NavigationStudy \
  -destination 'platform=iOS Simulator,id=059FFE88-F2FF-4200-A1D9-C09D45908C70' \
  -derivedDataPath <isolated-path> -resultBundlePath <isolated-path> \
  -only-testing:NavigationStudyUITests/NavigationStudyUITests/testFoodDraftReviewExplainsFoodNavigationAndStorage \
  -only-testing:NavigationStudyUITests/NavigationStudyUITests/testMedicationDraftReviewExplainsMedsRemovalAndStorage \
  -collect-test-diagnostics never
```

The mutant `.xcresult`, log and machine-readable summary are preserved here. The original campaign report remains unchanged, SHA-256 `bfe857c9302687a195ac53f76a5a8d5fef4fe83d40187675a8237372857a633b`. No physical-device, fresh full-campaign or production-app claim follows.
