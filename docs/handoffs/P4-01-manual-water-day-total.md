# P4-01 manual water additions and reporting-day totals

HabitsDomain now projects supplied manual water additions into reporting
days. It preserves event identity, time and captured zone. It rejects
duplicate and foreign-workspace records, sums exact canonical millilitres,
and leaves days with no additions absent.
[Manual water history](../../frontend/Packages/ProductCore/Sources/HabitsDomain/ManualWaterHistory.swift)
· [Exact quantities](../../frontend/Packages/ProductCore/Sources/DomainTypes/Quantity.swift)

Separate code review and testing approved
`9a6532a9fef6dc45efcb6329210c5a6b26c3a198`. ProductCore passed 92 host tests
and four independently authored probes. The tester caught both a decimal
rounding fault and a reporting-zone substitution in disposable copies.
[Implementation checks](../../evidence/P4-01-manual-water-day-total/implementation-checks.json)
· [Code review](../../evidence/P4-01-manual-water-day-total/independent-review.json)
· [Independent test](../../evidence/P4-01-manual-water-day-total/independent-test.json)

This component handles additions. Explicit zero through daily replacement,
durable changes and undo, display-unit conversions, imported water sources
and reviewed targets retain their own acceptance scope. No data migration
is required.
