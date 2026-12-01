# P3-02 fasting session history validation: independent test

**Verdict: GREEN for the reviewed pure collection validator.** It validates supplied nondeleted values in one workspace; it is not a database constraint, concurrent-write lock, sync conflict solution, correction authorization policy or app feature. P2/P3 and physical-device gates remain open.

Independent testing used Xcode 27.2 (27B52), Apple Swift 6.4.2 and a newly created iPhone 17e simulator on iOS 27.2. Reviewed ProductCore files were copied into a scratch package. The following hashes matched before and after testing:

| File | SHA-256 |
| --- | --- |
| `ProductCore/Package.swift` | `9808715f9ccd32b263c2d07e0b6234b030da77f9a9d63f4dc8f6775101ea871a` |
| `ProductCore/Sources/FastingDomain/FastingSessionHistory.swift` | `e326097f51fe27dc2ad591bbc470bf78f7541595eb09cbe3ae93451b99410d5a` |
| `ProductCore/Tests/FastingDomainTests/FastingSessionHistoryTests.swift` | `74f0b84f3c30b3f9b42ee0476bc83e4bfd74a1686e4b048f9dd709710dc25586` |
| `ProductCore/Sources/FastingDomain/FastingSession.swift` | `c5f2b836f2a2910cd1533e37a5fb66eca687ef190fa8e7e1eb922b9203e98ec5` |
| `ProductCore/Sources/DomainTypes/Instant.swift` | `2a1dbf99f6580d652e403f09e06d3a5023b6224a8bc7d1c1db54c753ce071f2f` |

The full ProductCore package suite passed **58/58 on iOS simulator and 58/58 on host**, including nine independent history tests. An exhaustive independent discrete-tick oracle checked **1,225 ordered pairs** drawn from 35 small finite and open-ended intervals. It checked acceptance against interval intersection and verified accepted values kept their supplied order. Separate cases covered adjacency in either input order, equal starts/endpoints, one-millisecond overlap, unsorted nested intervals, an active interval before/at/after completed intervals, multiple active sessions, duplicate IDs and foreign workspaces. [iOS summary](independent-fixtures/ios-summary.json), [iOS log](independent-fixtures/ios.log), [host log](independent-fixtures/host.log)

A completed interval ending at `Instant.maximum` was accepted immediately before an active interval starting at that same maximum; the active end was not treated as a finite maximum sentinel. A reached target left its session active and adding a second active session failed without changing the original history. Failed adds and replacements for duplicate, foreign, missing, overlapping or extra-active sessions preserved the prior history. A valid explicit same-ID replacement preserved the supplied revised timestamps and original array position; this observation does not authorize a user correction or bypass a future command policy.

A watchOS simulator Release **build** succeeded, and a Swift 6 strict-concurrency probe transferred the immutable history value through a detached task. These checks do not establish watch runtime, shared persistent mutation safety or a real-device result. [Watch build](independent-fixtures/watch.log), [Sendable probe](independent-fixtures/SessionHistorySendabilityProbe.swift)

All data was synthetic. The independent simulator was shut down, deleted and confirmed absent after test processes exited. The [independent test harness](independent-fixtures/IndependentSessionHistoryTests.swift) records the oracle and boundary cases; tombstones/deletion, persistent transaction races, cloud arbitration, clinical policy and UI are outside this component.
