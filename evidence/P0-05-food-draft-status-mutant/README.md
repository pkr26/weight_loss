# Native food-draft status mutation probe

This paired diagnostic targets prior campaign survivor `mut_ad36308b37a52b26`, which swaps the two `draft.isDirty` message branches in `StudyTabs.root(_:)`. The unmodified source SHA-256 is `fbc6c18ef6cd97842cd8c27e49431aef8d1b12e51c38983030d425208507cf0b`; the isolated mutant SHA-256 is `9d65ed5adc69bcd56d1814e00b956c82011c0984f8400b6b0beedfc711f3cc4b`, matching the campaign. The exact one-line patch is in `mutant.diff`. Both isolated copies used identical native UI test SHA-256 `e2276d94e0980bf5a5d92d237ae0b6043d4af848a8a76ba3a2019015dce55347`.

`testFoodDraftStatusDistinguishesRetainedAndSessionSaved` creates a synthetic food draft and keeps it, saves that draft for the study session, then edits and keeps it again. It checks the visible retained/saved/retained status at each step, rejects the opposite label and confirms the draft text is preserved. The baseline passed 1/1. The exact mutant built, launched and failed the intended expected/wrong-label assertions at all three transitions. This is an assertion kill for this single selected mutant in this paired probe, not a recomputed campaign score.

Baseline and mutant app executable SHA-256 values were `33bcd55ed8757f828b647ffe7fa59c5ed85f9530686eb336a8b8ada2d48052c4` and `585deb3b237ead42d0495c4b9f4bab08b05e9937d7bb4bcc216a20c9a8590120`. The installed simulator app matched the mutant executable after the run; the installed mutant test runner matched its build (`7eae7fa216602d3d3f3bfa16c5eb6f6c939bf3d9aa5822ea6a90e225a572d00f`) and its test bundle matched (`da671d5851eda36146bce5e6f710e2265156dc3212419932d0e835f8c2adf10a`). The baseline app was then reinstalled and its executable hash verified.

Xcode 27.2 (27B52), iOS 27.2 simulator `059FFE88-F2FF-4200-A1D9-C09D45908C70`. Each isolated copy used the same command with separate derived-data and result-bundle paths:

```text
xcodebuild test -project NavigationStudy.xcodeproj -scheme NavigationStudy \
  -destination 'platform=iOS Simulator,id=059FFE88-F2FF-4200-A1D9-C09D45908C70' \
  -derivedDataPath <separate-path> -resultBundlePath <separate-path> \
  -only-testing:NavigationStudyUITests/NavigationStudyUITests/testFoodDraftStatusDistinguishesRetainedAndSessionSaved \
  -collect-test-diagnostics never
```

Both `.xcresult` bundles, logs and machine-readable summaries are preserved here. The original campaign report remains unchanged, SHA-256 `bfe857c9302687a195ac53f76a5a8d5fef4fe83d40187675a8237372857a633b`. No physical-device, full-campaign or production-app claim follows.
