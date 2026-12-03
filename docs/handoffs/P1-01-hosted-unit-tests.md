# P1-01 hosted iPhone unit-test target

The generated `FastingAppTests` bundle runs inside the iPhone app host. The
existing UI test target remains in the shared scheme. The new tests exercise
the local Meds preference model with an in-memory actor. A successful change
loads in a second model, and a failed save preserves the previously loaded
value in both the first model and the store.
[XcodeGen project](../../frontend/project.yml)

Separate code review and testing were green on
`36b74da3f1fc90ca22226e680aadf88272bdd0d3`. A fresh generation with the
checksum-pinned XcodeGen 2.46.0 reproduced the project byte for byte. Both
Debug hosted tests passed on a disposable iPhone 17e simulator running iOS
27.2 build 24B8117 under Xcode 27.2 build 27B52. The reviewer confirmed the
existing app, signing and embedding settings. The independent tester also
verified the built widget and nested Watch complication in the app bundle.
[Local checks](../../evidence/P1-01-hosted-unit-tests/implementation-checks.json)
· [Code review](../../evidence/P1-01-hosted-unit-tests/independent-review.json)
· [Independent test](../../evidence/P1-01-hosted-unit-tests/independent-test.json)

D046 allows this local implementation while P0 acceptance remains open.
P1-01's final acceptance still depends on the P0 toolchain package. There
are no data migrations. The next local component is the P1-02 read-only
fasting history boundary.
