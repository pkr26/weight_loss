# P2-01 protected store bootstrap: independent test

**Verdict: GREEN for the reviewed synthetic-only component.** This is not
evidence that a real-health store, physical-device encryption, backup/restore,
locked-device behavior, data recovery, atomic outbox, or any P2 phase gate is
complete. The implementation is not connected to the product app.

The independent tester used Xcode 27.2 (27B52), macOS, and a newly created
iPhone 17e simulator running iOS 27.2. The simulator was shut down and deleted
after the test processes exited; its absence was checked. The reviewed source
was copied to scratch and matched the security review before and after tests:

| Reviewed file | SHA-256 |
| --- | --- |
| `Package.swift` | `0bcfb775aa6c5f1e124f1b90dc00890461ef9b295d07bc595677f419d3d7c70b` |
| `Sources/ProtectedLocalStore/FixtureSchema.swift` | `fc632c53845c691ad0fa5f959ed7e51aa4d39f3c4336d27e9a95ab6cfe00492c` |
| `Sources/ProtectedLocalStore/ProtectedFixtureStore.swift` | `463e1ea494cd51b7d8fcb5c787153f3244e652b19bd6279e5abad8c2bca78dae` |
| `Tests/ProtectedLocalStoreTests/ProtectedFixtureStoreTests.swift` | `c11af6a4743802de2a9f7f525ae245d5bb046f64ce127de061aef18a34937a1e` |
| `README.md` | `f511ce7ef142d63f010fc4c2bd7c2b25ef444a8e0f2854dcd83405eadfc7c573` |

## Independent results

- The iOS simulator package suite passed **27/27**: 15 implementation tests
  and 12 separately written tests. The latter exercised a detached SQLite
  backup, unknown marker and missing marker preservation, an actual alien
  SwiftData schema with the expected marker, a live incompatible WAL,
  structurally corrupted data with intact metadata, corrupt SQLite/WAL/SHM
  preservation, a changed backup-exclusion attribute through another URL,
  protected preflight snapshot verification, an unexpected scratch file,
  verifier failure/invalidation, same-process busy behavior, and the real
  simulator platform verifier. See [iOS summary](final/ios-isolated-summary.json).
- The macOS package suite passed **26/26** with its final isolated temporary
  root. On macOS, the platform-verifier synthetic test returned unavailable
  after creating a synthetic SQLite file and marker. Those residual files were
  preserved until the test process exited and then removed with the test-owned
  root. Their protection was not established. The platform iOS simulator test
  independently observed a fail-closed result before SQLite creation.
- A separate scratch XCUITest host passed an actual process lifecycle: save a
  synthetic record, release its handle, observe same-process `busy`, terminate
  and relaunch the app, inject a post-open verification failure, observe another
  `busy`, terminate and relaunch again, then recover the saved record. The test
  is not the shipping app. See [lifecycle summary](final/lifecycle-summary.json).
- Separate iOS simulator CLI processes used the reviewed debug module and a
  unique synthetic simulator temporary directory. The holder saved record 313
  and printed `SYNTHETIC_LOCK_HELD`; a concurrent second process printed
  `EXPECTED_BUSY` (exit 0); the holder self-terminated with SIGKILL (exit 137);
  a fresh process printed `SYNTHETIC_RECORD_RECOVERED` (exit 0). This verifies
  the sampled simulator contention/crash path, not device reboot behavior.
- A clean Release iOS-simulator package build passed. A separate `swiftc
  -typecheck` probe against the Release module failed as expected because the
  synthetic-directory initializer and `writeSyntheticFixture` API do not
  exist in that build. See [compiler output](final/release-seam-probe.log).
- No `vnode unlinked while in use` warning appeared in the final iOS suite or
  lifecycle Xcode output. Filtered simulator log queries for the final test
  process and lifecycle host returned no such events; `getpwuid_r` produced a
  simulator-log diagnostic, retained in the corresponding log files. This is
  a bounded observation, not proof that every framework file handle is closed.

## Failed tests and fixture corrections retained

The first reviewed implementation failed two byte-preservation assertions.
Those failures and the subsequent no-reopen/no-unlink checkpoint diagnostic are
retained under [diagnostic-initial](diagnostic-initial/README.md). The corrected
implementation retains its container and lock for the process lifetime.

For the corrected revision, the first independent v2 iOS run had one test
fixture setup failure: SQLite could not inspect a detached WAL-mode backup in
read-only mode because its WAL/SHM did not yet exist. This occurred before the
product store was invoked. Opening that disposable fixture read-write for the
inspection, closing it, then corrupting and testing it yielded the final passing
run. The earlier failed result is retained in
[fixture setup summary](final/fixture-setup-failure-summary.json).

The first macOS run used a simulator-specific assertion that a denial must
occur before a SQLite file exists. The actual macOS denial occurred later; the
failing [host log](final/host-tests.log) is retained. The final host assertion
checks safe denial and preserves any synthetic residue rather than treating it
as a protection success. A dedicated root used by the final host run was removed
only after the test process exited. Earlier exploratory host runs used uniquely
named synthetic directories under the system temporary directory but did not
record each individual path; they were left for OS cleanup rather than risking
deletion of unrelated files.

## Reproduction and artifacts

The [final](final/) directory contains the independently written Swift package
tests, simulator worker, XcodeGen host, XCUITest, Release negative-compile
probe, result summaries and relevant logs. To reproduce, copy the reviewed
`frontend/Packages/ProductData` package to a disposable directory, add
`IndependentProtectedStoreTestsV2.swift` to its test target, create and boot a
new iPhone 17e simulator, and run `xcodebuild -scheme ProductData -destination
'platform=iOS Simulator,id=<test-udid>' -parallel-testing-enabled NO
CODE_SIGNING_ALLOWED=NO test`. Run `swift test` with `WL_P2_TEST_ROOT` and
`WL_P2_INDEPENDENT_ROOT` pointing to a newly created temporary child directory,
and remove that root only after the test process exits.

The lifecycle host is generated from `lifecycle-project.yml` with the pinned
XcodeGen 2.46.0, using the scratch package copy and the supplied `Host`/`UITests`
files. The worker is compiled for `arm64-apple-ios18.0-simulator` against the
scratch Debug `ProtectedLocalStore.o`; run holder, contender and reader with
`xcrun simctl spawn` in the same newly created simulator and a unique temporary
directory. Never point these synthetic probes at an existing user store.

The test seam replaces platform protection verification for synthetic data.
The test checked actual backup-exclusion resource values and per-file calls,
but a simulator does not establish an actual device's encryption or backup
archive contents. Scratch snapshots/reference containers are deliberately
retained until process exit; unbounded accumulation and real-data cleanup need
separate design before production use. The source explicitly configures
CloudKit `.none` and checks group-container identity; this test did not establish
production entitlements, a live account, cloud sync or network behavior.
