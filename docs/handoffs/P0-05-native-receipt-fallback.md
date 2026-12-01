# P0-05 receipt-path mutation fallback

Independent code reviewer `/root/execution_review` and independent tester
`/root/native_audit` both gave green verdicts on the fallback task revision
`713fad093a0ef584e4c3f107ba55fabd228cb37b` and frozen native source revision
`11be06f5d8a930be9c55e4db9ec7d9b8d6b43c62`. The review confirmed the exact
UTF-8 range, source hash, replacement, unchanged test suite and classification
rules. The independent test checked the exact 26 test methods and verified
installed executable hashes before and after each run.
[Task brief](../tasks/P0-05-native-receipt-fallback.md)
[Independent test](../../evidence/P0-05-native-receipt-fallback/independent-test.json)

The baseline and exact `mut_c5c930a571a8a25e` mutant each passed 26 of 26
cases on the same dedicated iPhone 17e simulator, iOS 27.2 build 24B8117.
The code-bearing dylibs differed. Both passed the dismissal receipt save and
process relaunch test. The simulator was deleted after the test. The test
record retains the original result bundle locations in the local cache.
[Binary checks](../../evidence/P0-05-native-receipt-fallback/mutant-binary-hashes.json)

The fallback classifies this candidate as a **survivor**. Retain the raw
campaign's uncovered row and reconcile this candidate once in the merged
inventory. A supplemental macOS Foundation probe produced equal final file
URLs despite different intermediate directory flags. The probe contributes
no mutation outcome or equivalent-mutant exclusion. The whole native
campaign and combined P0 phase rate remain pending.
[Host probe](../../evidence/P0-05-native-receipt-fallback/host-url-probe.txt)
