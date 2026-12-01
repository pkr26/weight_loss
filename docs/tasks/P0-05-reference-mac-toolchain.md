# P0-05 reference Mac toolchain

Baseline `0d1ed0f`. The lead owns the local reference configuration and
checks. An independent reviewer and tester verify the same final revision.

Record the observed Xcode, Swift, SDK, installed simulator and developer
tool versions through the existing read-only doctor. Restore the already
selected SwiftLint and SwiftFormat archives to their versioned user cache
targets after checking the archive and binary SHA-256 pins. Verify the
selected tool licenses and exercise each Swift tool on a valid fixture
and a known failure. Keep the CLI tool selection scoped to the current
process.

The local reference check covers the recorded Mac build. The independent
hosted CI and container/image compatibility evidence remain open. Keep
physical-device execution in the P10 ledger. No production service,
global tool configuration or product source changes.
