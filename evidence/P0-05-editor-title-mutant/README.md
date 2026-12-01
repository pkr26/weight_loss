# Native editor-title mutation probe

This paired diagnostic targets prior native campaign survivor `mut_46a997fbcc15ae21`, which swaps the food and Meds editor-title branches in `StudySheet.body`. The unmodified source SHA-256 is `fbc6c18ef6cd97842cd8c27e49431aef8d1b12e51c38983030d425208507cf0b`; the isolated mutant SHA-256 is `d7c0de6a0f9b71b9c200050723f6ab13687e30cd4932d7ec2f5c336b8791afac`, matching the campaign. The exact one-line patch is in `mutant.diff`. Both copies used identical native UI test SHA-256 `af70613ecc64dc3802749e4a876e5bb104f10169bfa25dab62f8bf5dcdc33bfe`.

`testFoodAndMedicationEditorsIdentifyTheirDrafts` opens both real synthetic editors, checks each expected visible heading and absence of the other heading, enters sample text, and completes the navigation. The baseline passed 1/1. The exact mutant built, launched and failed the intended expected/wrong-heading assertions for both editors. This is an assertion kill for this single selected mutant in this paired probe, not a recomputed campaign score.

Baseline and mutant app executable SHA-256 values were `3a0a6e537cd0a355d61953aca6d2878fdd15545989a59461fecb4eef9f9de292` and `0b852a879d01083be7003945a1dd8c8f5e88c7be732859bb46f49f6f7ca20971`. The installed simulator app matched the mutant executable after the run; the installed mutant test runner matched its build (`7eae7fa216602d3d3f3bfa16c5eb6f6c939bf3d9aa5822ea6a90e225a572d00f`) and its test bundle matched (`4fc2929819a4ee83dec55985afae9c44028cb57f2fb4480c3327803b631830c6`). The baseline app was then reinstalled and its executable hash verified.

Xcode 27.2 (27B52), iOS 27.2 simulator `059FFE88-F2FF-4200-A1D9-C09D45908C70`. Each isolated copy used the same command with separate derived-data and result-bundle paths:

```text
xcodebuild test -project NavigationStudy.xcodeproj -scheme NavigationStudy \
  -destination 'platform=iOS Simulator,id=059FFE88-F2FF-4200-A1D9-C09D45908C70' \
  -derivedDataPath <separate-path> -resultBundlePath <separate-path> \
  -only-testing:NavigationStudyUITests/NavigationStudyUITests/testFoodAndMedicationEditorsIdentifyTheirDrafts \
  -collect-test-diagnostics never
```

Both `.xcresult` bundles, logs and machine-readable summaries are preserved here. The original campaign report remains unchanged, SHA-256 `bfe857c9302687a195ac53f76a5a8d5fef4fe83d40187675a8237372857a633b`. No physical-device, full-campaign or production-app claim follows.
