# P0-05 typed study link handoff

The synthetic native test types an unsupported path and submits it with Go.
It checks that the keyboard dismisses, Today stays selected and the
unsupported-link notice is present. Implementation and independent baselines
passed both the new case and the existing hidden Meds link check on iPhone
17e Simulator.

Code review by `/root/execution_review` and testing by `/root/native_audit`
were green on `07be4a3ee3330e182c71612f0c1d0a33017674a5`. In the
independent test, the exact original mutant built, launched and failed the
intended focus-release assertion. Go, the rejection notice and Today
selection were observed on the mutant. Its actual installed implementation
dylib differed from baseline and matched the tested build. All app and test
binary hashes matched their respective builds before and after each run.
[Independent result](../../evidence/P0-05-link-keyboard-mutation/independent-result.json)

This is one targeted assertion kill. The full native mutation campaign and
deferred physical assistive input checks remain open. No runtime source or
product state changed.
