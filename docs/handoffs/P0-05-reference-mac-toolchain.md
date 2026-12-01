# P0-05 reference Mac toolchain handoff

The [local configuration](../../config/toolchain.P0-local.json) records 12
successful probes on the reference Mac, including Xcode 27.2 (27B52), Swift
6.4.2, the four Apple SDKs, installed runtimes and selected developer tools.
The restored SwiftLint and SwiftFormat archives and binaries matched the
previously reviewed SHA-256 pins. The four selected prototype tools matched
their pinned binary and checked-in primary license hashes.

Independent code review by `/root/execution_review` and testing by
`/root/native_audit` were green on
`5d4dd2733c683a1ca4c824cffabf341cf5a9d646`. SwiftLint and SwiftFormat accepted
clean fixtures and rejected known faults. A changed scratch Watch Simulator
SDK pin produced a version mismatch. All 11 doctor unit tests passed.
[Independent result](../../evidence/P0-05-reference-mac-toolchain/summary.json)

The aggregate doctor check still exits 1. Actual hosted runner verification
and container/database/Edge-image compatibility and license evidence remain
open. The local snapshot retains both installed iOS 27.2 runtime IDs. The
minimum-version simulator remains unavailable and no physical check ran.
There are no global developer configuration, product or deployment changes.
