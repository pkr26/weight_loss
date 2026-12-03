# P1-02 reporting day key

`P1-02-reporting-day-key` starts at `7718dca` under D046. The lead owns
the DomainTypes change. Separate independent review and testing use the
same final revision. The P1-02 package has no standalone product IDs.

Implement the canonical Gregorian `YYYY-MM-DD` DayKey and conversion from
an Instant using a supplied reporting time zone. Reuse the existing
Gregorian Instant parser and formatter. Reject noncanonical strings and
calendar dates outside the represented years. For an instant at an offset
transition, use the offset for that instant. The reporting zone comes from
the caller's policy. Profile persistence, policy revisions and regrouping
of stored history remain with their owning packages.
[Time contract](../data-and-sync.md#3-time-and-quantity-encoding)
· [Code boundaries](../architecture.md#51-shared-value-contracts)

Own `DayKey.swift`, the shared Instant wire logic, `DayKeyTests.swift`, this
task, handoff, evidence and coordinated ledger files. Verify with the host
ProductCore test suite. Exercise serialization, invalid Gregorian dates,
Gregorian era edges, two explicit zones, and the day boundary before and
after a daylight-saving offset change. There is no persisted data migration.
