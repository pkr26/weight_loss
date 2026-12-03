# P7-01 earned award collection visibility

MotivationDomain keeps visibility separate from the immutable earned fact.
Hiding or unhiding targets one record and preserves the original earning
information. Retained history with removed support exposes no supporting
IDs, including after later visibility updates. The workspace collection
refuses duplicate awards and duplicated rule milestones in one version.
[Award collection](../../frontend/Packages/ProductCore/Sources/MotivationDomain/AwardCollection.swift)

Separate code review and testing approved
`7c0d092f42b5574c6e9988179be2ebfbe659524a`. ProductCore passed 103 tests
and four independent probes. The probes caught deliberate re-exposure of
support details and replacement of the original earned time.
[Implementation checks](../../evidence/P7-01-award-collection-visibility/implementation-checks.json)
· [Code review](../../evidence/P7-01-award-collection-visibility/independent-review.json)
· [Independent test](../../evidence/P7-01-award-collection-visibility/independent-test.json)

The collection consumes supplied facts. Reviewed qualification rules,
durable visibility, erasure, social access and native presentation remain
separate. There is no data migration.
