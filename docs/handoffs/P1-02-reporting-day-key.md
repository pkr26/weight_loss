# P1-02 reporting day key

`DayKey` represents one canonical Gregorian day. It validates `YYYY-MM-DD`,
serializes as a single string and sorts in calendar order. An Instant maps
to a DayKey using the caller's reporting zone and the offset at the recorded
instant. This supports daylight-saving changes, fractional offsets and
skipped civil days without changing the recorded Instant.
[DayKey](../../frontend/Packages/ProductCore/Sources/DomainTypes/DayKey.swift)
· [Time contract](../data-and-sync.md#3-time-and-quantity-encoding)

Separate code review and testing approved
`d44934043b6c94d1017c2d59b7952a68b192781f`. The host ProductCore suite
passed 81 tests. Six independently authored tests also passed. They detected
two deliberate offset faults in a disposable checkout and passed again after
restoration. [Implementation checks](../../evidence/P1-02-reporting-day-key/implementation-checks.json)
· [Code review](../../evidence/P1-02-reporting-day-key/independent-review.json)
· [Independent test](../../evidence/P1-02-reporting-day-key/independent-test.json)
· [Independent test source](../../evidence/P1-02-reporting-day-key/independent/IndependentReportingDayTests.swift)

The existing Instant public contract remains compatible. There is no schema
or data migration. Profile reporting policy, durable repository observation
and historical regrouping remain open in their owning packages. Local P1
development can continue under D046 while phase acceptance stays gated.
[Execution sequence](../phase-execution.md)
