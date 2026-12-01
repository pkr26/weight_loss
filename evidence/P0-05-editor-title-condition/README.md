# Native editor-title condition mutation probe

This diagnostic targets prior native campaign survivor `mut_6d32aec2e61de7ac`, which changes the food/Meds editor-heading condition from `kind == .food` to `kind != .food` without swapping the strings. The unmodified source SHA-256 is `fbc6c18ef6cd97842cd8c27e49431aef8d1b12e51c38983030d425208507cf0b`; the isolated mutant SHA-256 is `a0b2546b5e4bdcde13f248faa80b7f2bf972e4ddeeb577b9f9be66acf9916a81`, matching the campaign. The exact one-line patch is in `mutant.diff`. The UI test source SHA-256 is `af70613ecc64dc3802749e4a876e5bb104f10169bfa25dab62f8bf5dcdc33bfe`.

The immediately preceding [editor-title baseline probe](../P0-05-editor-title-mutant/README.md) used the identical unmodified source and test hashes, same Xcode and simulator, and passed the test. It is reused here rather than represented as a new baseline run. The isolated condition-inversion mutant built and ran the same `testFoodAndMedicationEditorsIdentifyTheirDrafts`; it reached both genuine editors and failed the expected/wrong-heading assertions in both. This is an assertion kill for this single selected mutant in this paired probe, not a recomputed campaign score.

The mutant app executable SHA-256 was `06e20dd9201ad44f667056eee4c5c96990fce855484aa4b9b1acf9b9312e183b`; the installed simulator app matched it. The installed mutant test runner matched its build (`7eae7fa216602d3d3f3bfa16c5eb6f6c939bf3d9aa5822ea6a90e225a572d00f`), as did its test bundle (`6df95af8b19780a8a98488026f3d83207d3fd04757a692756b83d7581876922c`). The prior baseline app (`3a0a6e537cd0a355d61953aca6d2878fdd15545989a59461fecb4eef9f9de292`) was reinstalled and its installed hash verified.

Xcode 27.2 (27B52), iOS 27.2 simulator `059FFE88-F2FF-4200-A1D9-C09D45908C70`. The mutant copy used:

```text
xcodebuild test -project NavigationStudy.xcodeproj -scheme NavigationStudy \
  -destination 'platform=iOS Simulator,id=059FFE88-F2FF-4200-A1D9-C09D45908C70' \
  -derivedDataPath <isolated-path> -resultBundlePath <isolated-path> \
  -only-testing:NavigationStudyUITests/NavigationStudyUITests/testFoodAndMedicationEditorsIdentifyTheirDrafts \
  -collect-test-diagnostics never
```

The mutant `.xcresult`, log and machine-readable summary are preserved here. The original campaign report remains unchanged, SHA-256 `bfe857c9302687a195ac53f76a5a8d5fef4fe83d40187675a8237372857a633b`. No physical-device, full-campaign or production-app claim follows.
