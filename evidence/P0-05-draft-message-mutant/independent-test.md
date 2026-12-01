# Independent native test: food versus Meds draft message

**Verdict: GREEN for the two bounded native regression tests; the selected mutant is killed.** The independently reviewed baseline passed both tests, and the exact campaign mutant failed both on the intended visible-copy assertions. This is one mutation result, not complete P0 mutation coverage or a phase-gate result.

## Exact revision and mutation

The reviewed test file SHA-256 was `c6c74fbda83738dffe145f2fa7b6213b1be941d94012430b2042416f5391ca1c`. The unchanged baseline UI source SHA-256 was `fbc6c18ef6cd97842cd8c27e49431aef8d1b12e51c38983030d425208507cf0b`; the isolated mutant source SHA-256 was `f7ac0dfd4e4e6ec91492ce89064e75cb7c0e7b7dcf69e354acef7ce13bc7b02a`. The single [source change](independent-fixtures/mutant.diff) was campaign mutant `mut_69668ca0fd4a462f`: `pendingDraft == .medication` became `!=` in the alert **message** condition. The alert-title condition was not changed. Shared product source was not mutated.

## Actual results

On a dedicated iPhone 17e iOS 27.2 simulator (24B8117), independent `xcodebuild` runs selected `testFoodDraftReviewExplainsFoodNavigationAndStorage` and `testMedicationDraftReviewExplainsMedsRemovalAndStorage`:

- Baseline: **2/2 passed**, no skips.
- Exact mutant: **0/2 passed**, no skips. Both tests reached the intended native alert and failed the relevant copy assertions: food review lacked the food explanation and displayed the Meds explanation; Meds review lacked the Meds explanation and displayed the food explanation. The mutant command exited 65 because of these test assertions. The full logs and structured test summaries are retained; this was not a build or simulator infrastructure failure.
- Neighboring baseline regressions `testWarmOSLinkResolvesTheOpenDraftBeforeRouting` and `testCancellingMedsRemovalReturnsKeyboardToTheExistingDraft` passed **2/2**. The baseline Navigation package host XCTest passed **1/1** (its invariant suite).

The baseline app was uninstalled before installing the mutant. The installed baseline executable hash matched its build (`658fb8104ded1228222e7dc34d600843ec19786faa46a2199d5449d22da2fdc7`); the installed mutant hash matched its distinct build (`6ad4b22c67f2c494811eac7476ff1a6c9a83084df1a15322d8c2bb3931647f5a`). This confirms the changed app binary, not a stale baseline binary, was tested.

Independent logs, structured summaries/test results, hashes, test source, mutation diff, and baseline/regression result bundles are in [independent-fixtures](independent-fixtures/). The independent full mutant `.xcresult` is retained at `/tmp/wl-draft-message-independent.bbaUbU/mutant.xcresult`; its 152 MB media bundle is not duplicated into the repository, while its structured failures and complete execution log are retained there. The dedicated simulator was shut down, deleted and confirmed absent. This synthetic simulator test does not establish physical-device VoiceOver, other OS versions, complete mutation coverage or product requirement verification.
