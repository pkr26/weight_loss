# Native comeback choice verdicts

Both verdicts apply to `cc4211881c296e69cfa75831bb59307984ca3baf`.

- Code review by `/root/execution_review` was green. The new XCTest exercises
  the actual food action and all three preview labels. The reviewer matched
  each assertion to the two original fault patches and checked the diff.
- Native testing by `/root/native_audit` was green on a fresh iPhone 17e,
  iOS Simulator 27.2 (24B8117), with Xcode 27.2 (27B52). The clean build
  passed the new comeback and existing dismissal/relaunch tests, 2 of 2.
  Each original patch ran in its own frozen copy. The two builds failed the
  intended XCTest assertions and produced valid result bundles.
  Each built app executable, debug dylib, test runner and test bundle matched
  its installed binary. The implementation dylib differed for both variants.

The condition inversion `mut_6bbd7631529c72d6` incorrectly exposed the food
action while continuing a break. The test failed the absence assertion, then
could not find the action after choosing the small step. The label swap
`mut_f69ae9281428fa02` failed six intended assertions covering Today,
Reminder and Coach before and after the break. These focused results leave
the original native campaign and whole-phase score unchanged.
