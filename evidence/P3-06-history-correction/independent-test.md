# Independent test: fasting history correction domain

**Verdict: GREEN for the bounded, pure value-domain correction component.** Independent review preceded testing. This does not establish persistent atomic correction, time-zone resolution, deletion/undo, reminders, sync, clinical policy, UI or completion of P3-06/P3.

## Frozen revision

SHA-256 hashes matched the reviewed candidate before and after testing:

| File | SHA-256 |
| --- | --- |
| `FastingHistoryCorrection.swift` | `700b864da97e6733b4e3d3cd182d882db86823b6abacc19fa7a930aa81ef4cf9` |
| `FastingHistoryCorrectionTests.swift` | `eb245a99dbfb72e4d2a2bf17834dad4e6131f9928cf54c3567b0bfc0653cc9bb` |
| `FastingSession.swift` | `c5f2b836f2a2910cd1533e37a5fb66eca687ef190fa8e7e1eb922b9203e98ec5` |
| `FastingSessionHistory.swift` | `e326097f51fe27dc2ad591bbc470bf78f7541595eb09cbe3ae93451b99410d5a` |
| `ProductCore/Package.swift` | `9808715f9ccd32b263c2d07e0b6234b030da77f9a9d63f4dc8f6775101ea871a` |

Independent tests were added only to a scratch copy of ProductCore. The final full package suite passed **78/78 on macOS** and **78/78 on an iPhone 17e iOS 27.2 simulator**, including 10 independent tests. A watchOS simulator Release build also succeeded; this is a build, not a watch runtime or device test.

## Independent coverage

- Explicit active-start and completed-interval changes preserved session/workspace identity, target, optional end reason, exact millisecond values, array order and unrelated sessions. Active state remained active even after the supplied target was reached; no end was invented. Nil and non-nil reasons were preserved.
- Foreign workspace, missing and stale expected values, wrong session kind, future, equal or reversed times, one-millisecond overlaps and active-session overlaps were rejected without modifying the original history. Exact half-open adjacency was accepted. A previously incorrect timestamp later than the caller's observation could be explicitly repaired to valid earlier instants; proposed future values were still rejected.
- Target end exactly at the maximum supported `Instant` was accepted for active and completed sessions; one millisecond beyond it and a checked large-target overflow were rejected without clipping or modifying the original. Minimum-to-maximum supported instants and absolute instants around a DST transition retained their supplied values. This does not resolve ambiguous or nonexistent local civil times.
- An independent discrete-tick oracle checked **1,296** proposed completed-session intervals across four input orders, with earlier/later completed sessions and an open-ended active session. It compared accepted/rejected results to occupied ticks, checked preserved order and exact timestamps, and checked the original history after every case.
- An explicit clock-review counterexample showed that a correction can be calculated while a separate value-semantic latch remains in `reviewRequired`. The correction neither enforces nor clears that latch. A future integration must bind and enforce clock review and preserve a safe stopping path; successful pure calculation is not authorization to persist.

Independent test source, host/iOS logs, iOS result summary and Watch build log are retained in [independent-fixtures](independent-fixtures/). All values were synthetic. Both dedicated simulators used during the checks were shut down, deleted and confirmed absent. Snapshot equality is not a persisted revision or an ABA/concurrent-write guarantee. Backfill, deletion/undo, time-zone provenance, protected storage and outbox, derived-data recalculation, user authorization, cross-device sync and physical-device behavior remain separate work.
