# P3-02 stateful clock observation: independent test

**Verdict: GREEN for the reviewed pure sampled-clock value.** The component detects a supplied backward wall-clock sample and returns an error without changing the prior value. It is not a clock-recovery interface, persistence or reboot policy, notification behavior, app integration or P3/device gate.

The independent tester used Xcode 27.2 (27B52), Apple Swift 6.4.2 and a new iPhone 17e simulator on iOS 27.2. Reviewed ProductCore files were copied to a scratch package; the following hashes matched before and after testing:

| File | SHA-256 |
| --- | --- |
| `ProductCore/Package.swift` | `9808715f9ccd32b263c2d07e0b6234b030da77f9a9d63f4dc8f6775101ea871a` |
| `ProductCore/Sources/FastingDomain/FastingClockObservation.swift` | `2fbad45246eb1cb3cc376cec4e3b3831255ebbc40b6d559cc594fbcd5e823b1b` |
| `ProductCore/Tests/FastingDomainTests/FastingClockObservationTests.swift` | `8fa885dae2b8d68306852874a0848fc11c1595739eebecf96bccb8b9eae1c7ba` |
| `ProductCore/Sources/FastingDomain/FastingTimerProjection.swift` | `604ef4000237f55f7ee542fd3050f8649b90af545d1d65d071ff8f10e97bab82` |
| `ProductCore/Sources/DomainTypes/Instant.swift` | `2a1dbf99f6580d652e403f09e06d3a5023b6224a8bc7d1c1db54c753ce071f2f` |

The full ProductCore package passed **64/64 on iOS simulator and 64/64 on host**, including nine independent observation tests. An independent oracle checked **2,145 previous/sample pairs**: equal and increasing samples preserved exact milliseconds, while lower samples were rejected and the last accepted observation remained unchanged. Additional tests covered an initial observation before start, repeated rejected rollback samples still after start, backward samples before start, target threshold and later values without automatic session ending, target changes without resetting the last sample, negative/overflowing targets, full Instant bounds and timestamp-free error descriptions. [iOS summary](independent-fixtures/ios-summary.json), [iOS log](independent-fixtures/ios-final.log), [host log](independent-fixtures/host-final.log)

**The warning is not latched.** An explicit test demonstrated that if a caller ignores a rollback error, the unchanged old value can accept a later sample. Integration must pause ordinary observations and commits after either clock-review error until a separately designed recovery decision. The value cannot enforce that caller behavior. It also cannot detect a forward jump, or a backward jump that recovers before the next sample; monotonic-clock and reboot handling remain separate work. No automatic correction or clinical meaning is inferred from these tests.

A watchOS simulator Release **build** and a Swift 6 strict-concurrency detached-task value-transfer probe passed. They do not establish watch runtime or physical-device behavior. [Watch build](independent-fixtures/watch.log), [Sendable probe](independent-fixtures/ClockObservationSendabilityProbe.swift)

All inputs were synthetic. The independently created simulator was shut down, deleted and confirmed absent after test processes exited. The [independent test harness](independent-fixtures/IndependentClockObservationTests.swift) contains the oracle and boundary cases.
