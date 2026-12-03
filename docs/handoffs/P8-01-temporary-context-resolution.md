# P8-01 purpose-scoped temporary context

GuidanceDomain resolves finite constraints for one workspace and local
purpose. It includes the start, excludes the end and reports only upcoming
transitions for the requested purpose. Active facts retain provenance and
carry just the requested scope.
[Temporary context](../../frontend/Packages/ProductCore/Sources/GuidanceDomain/TemporaryContext.swift)

Separate code review and testing approved
`89efb79748a94eefda77424a15a3cf6f6cdfb04f`. ProductCore passed 108 tests.
Five independent tests also passed. They reproduced the initial scope
equality leak and caught deliberate scope and expiry regressions.
[Implementation checks](../../evidence/P8-01-temporary-context-resolution/implementation-checks.json)
· [Code review](../../evidence/P8-01-temporary-context-resolution/independent-review.json)
· [Independent test](../../evidence/P8-01-temporary-context-resolution/independent-test.json)
· [Initial finding](../../evidence/P8-01-temporary-context-resolution/initial-review.json)

Durable shared context, open-ended reconfirmation, effective-key hashing,
provider consent and qualification retain their separate acceptance work.
There is no data migration.
