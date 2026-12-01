# P3-02 deterministic timer projection: independent test

**Verdict: GREEN for the reviewed pure timer-projection component.** The full iOS ProductCore package suite remains **failed** because existing FastEnd contract fixtures were unavailable to its simulator test runner; that separate test setup needs correction. This verdict does not establish P3 completion, a running fast, persistence, clinical eligibility, reminders, UI or real-device behavior.

Independent testing used Xcode 27.2 (27B52), Apple Swift 6.4.2 and a newly created iPhone 17e simulator on iOS 27.2. Reviewed files were copied into a scratch package. Exact source hashes matched before and after testing:

| File | SHA-256 |
| --- | --- |
| `ProductCore/Package.swift` | `3e9275b861942b115a78d94341a0c233af9eb84bc31fbcf2ce5c63da422e29f7` |
| `ProductCore/Sources/FastingDomain/FastingTimerProjection.swift` | `604ef4000237f55f7ee542fd3050f8649b90af545d1d65d071ff8f10e97bab82` |
| `ProductCore/Tests/FastingDomainTests/FastingTimerProjectionTests.swift` | `280c6733b1d27d06b0fbe94f4aef01372f58aa969459c6db420decaedb28e903` |
| `ProductCore/Sources/DomainTypes/Instant.swift` | `2a1dbf99f6580d652e403f09e06d3a5023b6224a8bc7d1c1db54c753ce071f2f` |

The targeted iOS simulator timer suite passed **13/13**: six implementation-authored cases and seven independent cases. The complete host package passed **40/40** after explicitly supplying the existing contract-fixture directory. Independent coverage included zero and one-millisecond elapsed times, crossing the Unix epoch, the full supported Instant span, invalid out-of-range instants, optional and zero targets, negative targets, maximum convertible target seconds and arithmetic overflow, one millisecond before/at/after the target, long after target without elapsed-time clamping, and an explicit error when observed time precedes start. A 1,000-case deterministic arithmetic oracle ran on host and simulator. [Targeted iOS summary](independent-fixtures/ios-timer-summary.json), [targeted iOS log](independent-fixtures/ios-timer.log), [host log](independent-fixtures/host-final.log)

The DST test used actual 2024 Los Angeles spring and fall transitions: in each case absolute elapsed time was one hour despite different local-clock changes. Repeated observations produced the same projection for the same inputs. A backward adjustment that remains after the start produced a smaller elapsed value: this stateless API cannot detect that event without a caller comparing successive observations. Zero target is a mathematical boundary in this function, not a recommended fasting duration. The validated Instant range cannot trigger elapsed-subtraction overflow; the target conversion overflow path was tested.

A watchOS simulator **Release build** succeeded; this was not a watch runtime or physical-device test. A Swift 6 strict-concurrency probe passed a projection through a detached task, and a negative compilation confirmed missing start or observed instants cannot be passed as `nil`. [Watch build](independent-fixtures/watch.log), [missing-input compiler output](independent-fixtures/missing-instants.log), [Sendable probe](independent-fixtures/TimerSendabilityProbe.swift)

The separate full iOS package run produced **31 passing and 9 failing tests**, with 17 failure assertions in existing FastEnd cases that attempted to read `/Contracts/v1/fixtures/fast-end.json`. The targeted timer run passed independently; it does not turn that full-package failure into a pass. The initial host scratch run also lacked its fixture-directory override and failed those fixture-dependent cases; its retained log predates the corrected host run. [Full iOS failure summary](independent-fixtures/ios-full-summary.json), [full iOS log](independent-fixtures/ios-full.log), [initial host log](independent-fixtures/host-initial-missing-fixture.log)

All inputs were synthetic. The independently created simulator was shut down, deleted and confirmed absent after test processes exited. Reproduction harnesses: [independent timer tests](independent-fixtures/IndependentTimerProjectionTests.swift), [missing-input probe](independent-fixtures/TimerMissingInstantProbe.swift), and [Swift 6 concurrency probe](independent-fixtures/TimerSendabilityProbe.swift). The projection reports target progress only; it does not automatically end a fast.
