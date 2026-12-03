# P3-02 prepare an End request with clock review

End preparation captures the active session and exact observed time. Valid
clock evidence produces the canonical optional-reason End payload. Missing,
foreign, stale or backward clock evidence preserves the stop request for
time review. A newly detected warning is returned so later actions can
retain it. Only the session-bound observation API can create this evidence.
[End preparation](../../frontend/Packages/ProductCore/Sources/FastingDomain/FastingEndPreparation.swift)

Separate code review and testing approved
`cdc2acf7192ad2d2abde5b83a47c25333c9215ad`. The host suite passed 88 tests
and all three independent tests passed. The tester rejected external raw
latch construction and caught three deliberate guard or retention faults.
[Implementation checks](../../evidence/P3-02-end-time-preparation/implementation-checks.json)
· [Code review](../../evidence/P3-02-end-time-preparation/independent-review.json)
· [Independent test](../../evidence/P3-02-end-time-preparation/independent-test.json)
· [Initial findings](../../evidence/P3-02-end-time-preparation/initial-review.json)

Native routing, durable request and review state, and commit-time expected
revision checks remain open. There is no data migration.
