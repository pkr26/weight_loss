# P1-01 iPhone UI test target

The generated iPhone project includes a UI-test target and a launch smoke
test for the welcome screen. The independent reviewer checked the target and
scheme. A separate tester regenerated the project with XcodeGen 2.46.0 and
passed the test on a disposable iPhone 17e simulator running iOS 27.2.
[Review](../../evidence/P1-01-ios-ui-test-target/independent-review.json) · [Test evidence](../../evidence/P1-01-ios-ui-test-target/independent-test.txt)

The tester's shell wrapper did not record the Xcode process exit code. The
Xcode log and result bundle report one passed test and no failures. Additional
native targets and product functionality remain open.
