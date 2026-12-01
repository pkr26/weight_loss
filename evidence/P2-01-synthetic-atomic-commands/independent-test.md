# P2-01 synthetic atomic commands: independent test

**Verdict: GREEN for the reviewed DEBUG-only synthetic fixture.** No real
health data, account, consent, network delivery or user-facing app integration
was exercised. This does not establish production atomicity, a durable guest
repository, disk-full or power-loss recovery, actual sync, file protection or
the P2 phase gate.

The independent tester used Xcode 27.2 (27B52), Apple Swift 6.4.2 and a newly
created iPhone 17e simulator running iOS 27.2. Source was copied into a scratch
package with its local ProductCore dependency; the following source hashes
matched the security review before and after testing:

| File | SHA-256 |
| --- | --- |
| `ProductData/Sources/ProtectedLocalStore/SyntheticAtomicCommandStore.swift` | `14c98ebff39e695d92d3385932e9e05b01d33f47308850a2aee8f1332966209c` |
| `ProductData/Tests/ProtectedLocalStoreTests/SyntheticAtomicCommandStoreTests.swift` | `5734ec1d6acded6f1daa2dbf1ca5cc05926218301d265b0896b4d77af35dddb2` |
| `ProductData/Package.swift` | `af05d50ccc8b2737076b9721357b8d4e476b22b3c8839d6ed3b5b852163d4446` |
| `ProductData/AtomicFixture.md` | `ce150a46c97df935243030b7b83c57e5fb209fe128663ba2278db066799290e5` |
| `ProductCore/Sources/DomainTypes/LocalCommandMetadata.swift` | `04be0f646760fb91252dbe0db402122cab0bbbe349db8b2cf9c8481cb297f234` |

## Results

- The fresh iOS simulator package run passed **34/34**: 15 existing protected
  store tests, nine implementation-authored atomic tests, and ten independently
  written atomic tests. The independent cases covered all six synthetic scopes,
  localOnly without outbox, workspace isolation, failures after staging record,
  receipt and outbox and before save, no pending writes carried into the next
  command, a post-save indeterminate result followed by identical replay, changed
  workspace/device/instant/record/value/scope with the same command ID, and
  concurrent identical, conflicting and distinct commands. They also checked a
  real different SwiftData schema with an expected marker and live WAL, and
  corrupt database/WAL/SHM byte preservation. [iOS summary](ios-summary.json)
- The host Swift package suite passed **33/33**: 14 existing protected-store,
  nine authored atomic and ten independent atomic tests. All test roots were
  newly created, synthetic, and retained until the test process exited; the
  independently created host root was then removed. [Host log](host-tests.log)
- Separate iOS simulator processes exercised a unique temporary fixture. A
  holder committed a localOnly command, received the deliberately injected
  **indeterminate after-save** result, printed `SYNTHETIC_ATOMIC_LOCK_HELD`,
  and held the store. A concurrent process returned `EXPECTED_BUSY` (exit 0).
  The holder self-terminated by SIGKILL (exit 137). A fresh process found the
  prior record and receipt with no outbox, replayed the identical command,
  rejected the same command ID with cloud scope, committed a new synthetic
  appSync command, and printed `CRASH_REPLAY_AND_SYNTHETIC_OUTBOX_PASSED` (exit 0).
- A subsequent separate process opened the now-existing synthetic store with
  SwiftData configured `allowsSave: false`. Its actual `ModelContext.save()`
  attempt failed and the fixture returned `indeterminate`; the process printed
  `ACTUAL_SWIFTDATA_SAVE_FAILED_INDETERMINATE` (exit 0). A further fresh process
  verified the previous value, two receipts and one synthetic outbox entry,
  replayed the last successful command, and printed
  `PRIOR_ATOMIC_STATE_PRESERVED` (exit 0). This is an actual read-only store
  save failure; it is not a disk-full, filesystem interruption or power-loss test.
- A clean Release iOS-simulator package build succeeded. Independent negative
  compilation against the Release module failed as expected because
  `SyntheticMutation` and `SyntheticAtomicCommandStore` are absent.
  [Compiler output](release-seam-probe.log)
- No `vnode unlinked while in use` warning appeared in the final iOS test
  output or the filtered simulator log for its test process. The log query
  emitted a `getpwuid_r` simulator diagnostic, retained in [ios-vnode.log](ios-vnode.log).
  This observation does not prove framework handle quiescence in every case.

The actual SwiftData read-only save failure caused the framework itself to print
the **synthetic** SQLite path. The fixture's own errors are data-free, but
framework-log redaction is not established; see the retained host log. Synthetic
preflight snapshot/reference files are retained for process lifetime and can
accumulate until OS cleanup. Their backup hint is not proof of device encryption
or an actual backup archive. Real-data retention and recovery need separate work.

## Reproduction

[IndependentAtomicCommandTests.swift](IndependentAtomicCommandTests.swift),
[AtomicSimulatorWorker.swift](AtomicSimulatorWorker.swift) and
[AtomicReleaseProbe.swift](AtomicReleaseProbe.swift) are the independent
harnesses. Copy the reviewed ProductData and ProductCore packages into sibling
scratch directories, add the independent test file to ProductData's test
target, and run `xcodebuild -scheme ProductData -destination
'platform=iOS Simulator,id=<new-test-udid>' -parallel-testing-enabled NO
CODE_SIGNING_ALLOWED=NO test`. Run `swift test` with `WL_P2_TEST_ROOT`,
`WL_P2_ATOMIC_TEST_ROOT` and `WL_ATOMIC_INDEPENDENT_ROOT` set to a newly created
child of the process temporary directory; remove only that root after the test
process exits.

Compile the worker for `arm64-apple-ios18.0-simulator` against the scratch
Debug `ProtectedLocalStore.o` and `DomainTypes.o`, then use `xcrun simctl spawn`
with a unique synthetic simulator temporary directory. Run `save-then-crash`,
`expect-busy` while its holder is active, `recover-and-apply`,
`real-readonly-save-failure`, and `verify-after-save-failure` in that order.
The holder deliberately terminates only itself. Never point this fixture at a
user's existing store. The independently created simulator was shut down, deleted
and confirmed absent after all test processes had exited.
