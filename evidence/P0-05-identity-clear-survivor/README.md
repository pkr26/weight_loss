# Native identity-clear survivor probe

This separate diagnostic does not change or recompute the frozen native campaign. The campaign's `mut_e693b770de5dc684` inverts `StudySession.confirmIdentityClear()`'s `identityClearReview` assignment from `false` to `true`. The baseline source SHA-256 is `fbc6c18ef6cd97842cd8c27e49431aef8d1b12e51c38983030d425208507cf0b`; the exact isolated mutant source is `011dd35b7f37e1d7fbcebbcba392ae271ec52685da267b1597faf5287f1f8999`, matching the campaign. The complete one-line change is in `mutant.diff`. The two copies contained the same UI test SHA-256 `c0b8fedafcfeaacd3501c536bcb35ee7a77da01562a5fed1c1e70a64b33e9c17`.

`testConfirmedIdentityClearAllowsSubsequentStudyLinkAndReview` exercises visible behavior: confirm clearing a synthetic draft, open the supported History OS link, check the Me tab, confirm the cleared draft does not return, and reopen/cancel the clear review. The baseline built and passed 1/1; the exact mutated copy also built and passed 1/1. The mutant therefore **survived this probe**. Its app binary SHA-256 `573b606e4512cf0c7275af67c11b2691a40c860f789cce536fa2dcce5fdcf338` differs from baseline `818c3dcf56ca096112458fe21ed599cba9fb6a6bbbf0bc9a35c4c90b39e0ac07`. The observation establishes only that these user-visible actions did not distinguish the builds; it does not prove equivalence for every possible interaction. [Apple documents that confirmation-dialog actions dismiss after running](https://developer.apple.com/documentation/swiftui/view/confirmationdialog%28_%3Aispresented%3Atitlevisibility%3Aactions%3Amessage%3A%29-2s7pz); this view's binding setter also clears the flag on dismissal. That interaction is a plausible explanation, not an independently traced runtime proof.

Xcode 27.2 (27B52), iOS 27.2 simulator `059FFE88-F2FF-4200-A1D9-C09D45908C70`. Each isolated copy used the same command, with separate derived-data and result-bundle paths:

```text
xcodebuild test -project NavigationStudy.xcodeproj -scheme NavigationStudy \
  -destination 'platform=iOS Simulator,id=059FFE88-F2FF-4200-A1D9-C09D45908C70' \
  -derivedDataPath <separate-path> -resultBundlePath <separate-path> \
  -only-testing:NavigationStudyUITests/NavigationStudyUITests/testConfirmedIdentityClearAllowsSubsequentStudyLinkAndReview \
  -collect-test-diagnostics never
```

Both `.xcresult` bundles, logs and machine-readable summaries are preserved here. The campaign report remains unchanged, SHA-256 `bfe857c9302687a195ac53f76a5a8d5fef4fe83d40187675a8237372857a633b`. No mutant kill, new campaign score, physical-device result or product-app behavior is claimed.
