# Independent test: protected recovery-stage admission

**Verdict: GREEN for the bounded, unconnected synthetic admission foundation.** The independent security review was GREEN first. This does not establish that a candidate can be restored, authorize real health data, prove physical-device protection or backup, or complete a phase gate.

## Frozen revision

SHA-256 values checked before and after the runs matched the review:

| File | SHA-256 |
| --- | --- |
| `RecoveryAdmission.swift` | `8b73ac4be49044ed00b63fccbb24691e00c5a914ce023514c768e3af96c27387` |
| `GuestLocalRepository.swift` | `4541794b1ec4af2c6fa4c0c64259e35385e0d12bc3dc4ef613afde6b5c355f66` |
| `RecoveryAdmissionTests.swift` | `8bf38bb69d3e9b65e6b4eb900bbb0768dc32b2651c2c6b92560876c275399530` |
| `RecoveryAdmission.md` | `09a0ac102bba9b46a72051bd7df19556a1bf338bb79433b24714e78d44e8ee34` |
| `Package.swift` | `af05d50ccc8b2737076b9721357b8d4e476b22b3c8839d6ed3b5b852163d4446` |

Testing used independent copies of ProductData and ProductCore. The copied package manifest added only independent worker targets; the production source and test files were unchanged.

## Results

- The complete ProductData regression suite passed **60/60 on macOS** and **64/64 on an iPhone 17e iOS 27.2 simulator**. The iOS Release library build succeeded. A positive external type-check compiled the production admission API; separate negative compilations rejected the synthetic initializer, failure enum, injected admission, and the package-internal repository schema. Full logs and result summary are in `independent-fixtures/`.
- Separate host and simulator processes seeded actual synthetic SwiftData guest repositories. An admission attempt while the source's original process held its repository lock returned busy and left source and stage root unchanged; after that owner exited, a new process admitted a candidate. A copy paused at the protected empty-destination barrier blocked a concurrent process under the held locks. Another process attempting admission while a completed stage owner remained alive was refused; it succeeded after that owner exited. A worker killed itself with SIGKILL during copying; the incomplete stage was preserved, and a later admission refused it without changing the preserved files. These are process-exit and kill tests, not power-loss tests.
- Both platforms rejected a real workspace B database presented under a syntactically valid workspace A marker, and a real device B database under device A's marker. Deliberately modified revision clocks, current payloads, and receipt fingerprints were also refused without completing a candidate; source fingerprints remained unchanged after fixture mutation. A mismatched source identity marker, an unpaired WAL/SHM, unknown source file, and hardlinked or symlinked source database were rejected without changing the source or outside sentinel.
- The process matrix tested all four injected interruption points and confirmed that later attempts preserved the resulting incomplete stage. Separate host probes removed the WAL or replaced the SHM after copying had begun: neither candidate completed, and subsequent attempts preserved the source and partial stage. The test itself deliberately performed those sidecar mutations; the component did not delete them.
- Unknown files, symlinks and hardlinks in the admission root blocked admission and remained unchanged. Actual source growth or replacement in the copy callback failed closed. Exact byte limits succeeded, one byte below source size was refused, and a count limit blocked a further stage. When a source grew after its initial size was checked, streamed snapshot bytes remained at 196,608 under the configured 201,193-byte limit and the attempt failed. On both host and simulator, deliberately understating an existing completion marker to one byte did not bypass quota accounting: current snapshot size caused the next admission to be refused.
- The independently observed destination had zero length, mode 0600, and a fresh `isExcludedFromBackup` value of true at the callback before source bytes were read. An injected protection-verifier failure left the destination empty and blocked later adoption. An injected failure on an existing stage's completion marker, after its owner exited, prevented another admission without changing its files. On the simulator, clearing that marker's exclusion produced an independently observed fresh value of false; a subsequent admission was refused and source and stage fingerprints were unchanged. Exclusion is an OS hint, can reflect ancestors, and does not prove backup behavior. DEBUG verifier injection does not prove Complete encryption on hardware.

## Diagnostics, scope and cleanup

Before the final review, an implementer-owned detached host fixture intermittently failed strict source ctime checking. A preliminary independent control using a genuine repository seeded in a process that exited completed 25 separate admissions with stable source DB metadata; this does not establish the cause of the intermittent failure or rule out later races. The implementer retained the strict check. A transient false refusal can leave a partial stage that blocks further admission; no cleanup or automatic repair is claimed. The [control log](independent-fixtures/control.log) is preserved.

The first iOS test invocation used a nonexistent `ProductData` scheme; its setup error is retained in `ios-initial-scheme-error.log`. The correct `ProductData-Package` scheme then passed. SwiftData intentionally emitted diagnostics containing synthetic paths during existing save-failure tests; framework-log redaction is not verified.

Limits cover the stage count and this component's streamed bytes, including conservative accounting for existing snapshot sizes. They do not bound reference stores, SQLite/Core Data sidecar growth, allocation, unknown files or total disk usage. The observed protection and lock results use DEBUG verification seams and cooperating processes in an app-private synthetic namespace; resistance to an actor with arbitrary same-sandbox access is outside this claim. The initial creation window for framework-created sidecars, real backup/restore, locked-device access, recovery continuity, retention, safe deletion, erasure and app integration remain open.

All independent worker processes exited before task-owned host fixtures were removed. The dedicated simulator was shut down, deleted and confirmed absent. Reproduction sources, full logs, Release probes, semantic and sidecar tests, and result summary are in [independent-fixtures](independent-fixtures/).
