# P3-02 sampled clock review latch: independent test

**Verdict: GREEN for the reviewed value-semantic latch.** A supplied backward or before-start sample returns a review-required value that retains the last accepted observation, if any. This does not implement durable enforcement, recovery UX, a safe-stop interface, persistence, authorization or P3/device gates.

The independent tester used Xcode 27.2 (27B52), Apple Swift 6.4.2 and a newly created iPhone 17e simulator on iOS 27.2. Reviewed ProductCore files were copied into a scratch package; these hashes matched before and after testing:

| File | SHA-256 |
| --- | --- |
| `ProductCore/Package.swift` | `9808715f9ccd32b263c2d07e0b6234b030da77f9a9d63f4dc8f6775101ea871a` |
| `ProductCore/Sources/FastingDomain/FastingClockReviewLatch.swift` | `424c0565e6797326d541e2a95468cab2ef17096e8063ae7a080689953d6c40e2` |
| `ProductCore/Tests/FastingDomainTests/FastingClockReviewLatchTests.swift` | `3becaf1930ac40dd26833c74abd03371212f2e0aa5557c796cb9cff6386694fe` |
| `ProductCore/Sources/FastingDomain/FastingClockObservation.swift` | `2fbad45246eb1cb3cc376cec4e3b3831255ebbc40b6d559cc594fbcd5e823b1b` |
| `ProductCore/Sources/FastingDomain/FastingTimerProjection.swift` | `604ef4000237f55f7ee542fd3050f8649b90af545d1d65d071ff8f10e97bab82` |

The full ProductCore suite passed **71/71 on iOS simulator and 71/71 on host**, including ten independent latch tests. An independent oracle checked **2,211 prior/sample pairs**. Before-start and backward samples produced the respective review state, preserved the previous accepted value and hid the current projection. Initial before-start produced review with no accepted sample. Equal and increasing samples remained monitoring. Repeated samples—including catch-up past the prior time—and target changes on the returned review value all failed with `reviewRequired` and did not clear or alter it. [iOS summary](independent-fixtures/ios-summary.json), [iOS log](independent-fixtures/ios.log), [host log](independent-fixtures/host.log)

Additional cases covered invalid and overflowing targets as input errors rather than false clock warnings, valid target changes, zero and maximum convertible targets, minimum/maximum Instant values, error descriptions without synthetic timestamp values, and a reached target without an automatic session-end transition. The value does not identify a session or workspace and a caller can discard/reconstruct it; an explicit test confirmed reconstruction can produce a new monitoring value. Integration must bind and durably enforce the returned warning against the correct session/workspace and provide a separately reviewed recovery decision.

That integration must also preserve an immediately accessible **safe stop** when the end instant is uncertain: retain a review-needed candidate rather than inventing a time or requiring the person to continue fasting. This component does not implement or verify that interface. Forward jumps and backward changes that recover between wall-clock samples remain undetectable. The tests do not establish a monotonic-clock or reboot policy.

A watchOS simulator Release **build** and a Swift 6 strict-concurrency detached-task value-transfer probe passed. They are not watch runtime or physical-device tests. All inputs were synthetic; the independent simulator was shut down, deleted and confirmed absent after test processes exited. [Watch build](independent-fixtures/watch.log), [independent harness](independent-fixtures/IndependentClockReviewLatchTests.swift), [Sendable probe](independent-fixtures/ClockReviewLatchSendabilityProbe.swift)
