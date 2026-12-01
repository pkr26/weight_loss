# P0-05 pinned XcodeGen handoff

The official XcodeGen 2.46.0 archive, binary and license matched the recorded
pins. A fresh isolated generation produced the prototype project, scheme and
Info.plist byte-for-byte. The generic iOS Simulator build passed independently
with Xcode 27.2. No tracked Xcode project was overwritten. The independent
review and test both passed.
[Review](../../evidence/P0-05-local-xcodegen/independent-review.json) · [Test](../../evidence/P0-05-local-xcodegen/independent-test.txt)

The result establishes the generator and current native build component.
It leaves production targets to P1-01 and the broader toolchain qualification
to the remaining P0 work.

GitHub publishes a standard Arm64 runner image with Xcode 27.2 (27B52), both
27.2 Apple mobile SDKs and an iPhone 17e simulator running iOS 27.2. The
independently verified source records the exact image and explicit developer
directory. Hosted execution remains pending. [Runner candidate](../../evidence/P0-05-tool-dependencies/xcode-27-hosted-candidate.json)
