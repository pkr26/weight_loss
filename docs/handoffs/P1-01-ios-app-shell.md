# P1-01 iOS app shell

The first product iPhone target builds from the XcodeGen project in `frontend/`.
It targets iOS 18 with Swift 6 strict concurrency and an iPhone-only device
family. The initial screen is a static welcome view. Product navigation and
features are assigned to subsequent components.

The independent reviewer found a generated iPad target setting, which was
corrected and re-reviewed. A separate tester reproduced generation with
XcodeGen 2.46.0 and passed a clean Xcode 27.2 generic simulator build.
[Code review](../../evidence/P1-01-ios-app-shell/independent-review.json) · [Independent test](../../evidence/P1-01-ios-app-shell/independent-test.txt)

The bundle identifier is a local development identifier. The Watch, extension
and test targets remain open under P1-01. P0 remains open for its required
evidence, and no product requirement is marked verified by this shell.
