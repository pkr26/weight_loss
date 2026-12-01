# P3-02 fasting session domain: independent test

**Verdict: GREEN for the reviewed pure session state machine.** It is not connected to the app, persistence, notifications or server commands. This does not establish clinical eligibility, overlapping-session enforcement, P3 completion or physical-device behavior.

The independent tester used Xcode 27.2 (27B52), Apple Swift 6.4.2 and a newly created iPhone 17e simulator running iOS 27.2. Reviewed ProductCore files were copied into a scratch package; these hashes matched before and after testing:

| File | SHA-256 |
| --- | --- |
| `ProductCore/Package.swift` | `9808715f9ccd32b263c2d07e0b6234b030da77f9a9d63f4dc8f6775101ea871a` |
| `ProductCore/Sources/FastingDomain/FastingSession.swift` | `bc7541d8210fabfbfa5b8bfe114a86c3670b6ddee3b451585a759b2f947184cd` |
| `ProductCore/Tests/FastingDomainTests/FastingSessionTests.swift` | `88434bec48d82411a8b3571d76f439c9747aa99589d43703b2b25880c4909352` |
| `ProductCore/Sources/FastingDomain/FastingTimerProjection.swift` | `604ef4000237f55f7ee542fd3050f8649b90af545d1d65d071ff8f10e97bab82` |
| `ProductCore/Sources/DomainTypes/FastEndCommand.swift` | `d6ca9e6c5c2207bfcc81b44a970949b6db3d8fa8125a9b13b4dbd760741b4c90` |

The full ProductCore package suite passed **49/49 on iOS simulator and 49/49 on host**, including nine independently written session cases. They covered start, target change and clearing while preserving IDs/start, active state at and long after the target, explicit end at the target, and early stopping one millisecond after start both with a target and without a target or reason. Completed duration came from the recorded start/end with millisecond precision; the original active value remained unchanged. Tests rejected future starts, clock observations before start, end at/before start, end after observed time, negative and overflowing targets, repeated end and target change after completion. Rejected operations left the original value unchanged. A 500-interval arithmetic oracle covered additional synthetic timestamps; spring/fall DST examples used absolute UTC intervals. [iOS summary](independent-fixtures/ios-summary.json), [iOS log](independent-fixtures/ios.log), [host log](independent-fixtures/host.log)

The largest representable target conversion and the full supported Instant span were checked. A zero target is a mathematical input, not a fasting recommendation. As with the timer projection, this value-only API cannot detect a clock adjustment that goes backward while remaining after the start without comparison by a caller. A watchOS simulator Release **build** succeeded; this is not a watch runtime or physical-device test. A Swift 6 strict-concurrency probe transferred a session value through a detached task. [Watch build](independent-fixtures/watch.log), [Sendable probe](independent-fixtures/SessionSendabilityProbe.swift)

There is an integration mismatch: the local session can end without a reason, while the current `FastEndPayload` wire initializer requires a non-optional `FastEndReason`. A negative compilation confirmed `nil` cannot be passed to that initializer. No automatic reason, mapping or contract change was introduced here; an adapter or contract decision needs separate review before connecting no-reason local ends to that wire command. [Wire probe output](independent-fixtures/wire-no-reason.log)

All inputs were synthetic. The independently created simulator was shut down, deleted and confirmed absent after test processes exited. Reproduction harnesses: [independent session tests](independent-fixtures/IndependentFastingSessionTests.swift), [wire probe](independent-fixtures/SessionNoReasonWireProbe.swift), and [Swift 6 concurrency probe](independent-fixtures/SessionSendabilityProbe.swift).
