# P6-01 completed fasting calendar by reporting day

ProgressDomain assigns each completed fast to one reporting end day and
retains the original session and exact elapsed duration. Active sessions
stay out of completed totals. An absent day stays absent. Reprojecting in
another zone leaves the raw records intact.
[Completed calendar](../../frontend/Packages/ProductCore/Sources/ProgressDomain/CompletedFastCalendar.swift)

Separate review and testing approved
`ad2e08867b7a79a3a4bb38a43112025c2cb5c4c3`. The host ran 99 ProductCore
tests and three independent tests. The independent tests detected deliberate
start-day attribution and active-record inclusion errors.
[Implementation checks](../../evidence/P6-01-completed-fast-calendar/implementation-checks.json)
· [Code review](../../evidence/P6-01-completed-fast-calendar/independent-review.json)
· [Independent test](../../evidence/P6-01-completed-fast-calendar/independent-test.json)

The projection consumes supplied workspace records. Durable history readers,
sync corrections and native calendar presentation remain open. There is no
data migration.
