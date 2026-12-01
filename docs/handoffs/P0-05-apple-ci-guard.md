# P0-05 Apple CI guard

The existing doctor now has a configuration for the published Arm64
`xcode-27` image, explicit Xcode 27.2 build 27B52 and the four iOS and watchOS
27.2 SDKs. A separate reviewer matched the configuration to the immutable
manifest. [Configuration](../../config/toolchain.P0-apple-ci.json) · [Published candidate evidence](../../evidence/P0-05-tool-dependencies/xcode-27-hosted-candidate.json)

Independent local testing matched the architecture, Xcode and SDKs and
correctly rejected the unpinned image and developer directory. The matching
fixture passed and each of its eight single-value changes was rejected.
[Independent test](../../evidence/P0-05-apple-ci-guard/independent-test.txt) · [Independent review](../../evidence/P0-05-apple-ci-guard/independent-review.json)

Actual hosted setup and boot/build evidence remain pending. The repository
retains the local developer configuration and production workflow ownership.
