# P5-01 manual meal components and nutrient totals

NutritionDomain accepts named manual meal components, positive servings
and optional nutrient values for the consumed portions. Each nutrient total
retains its own coverage and preserves explicit zero. Energy remains the
amount supplied by the user. Duplicate component IDs and invalid or
unrepresentable amounts fail validation.
[Manual meal composition](../../frontend/Packages/ProductCore/Sources/NutritionDomain/ManualMealComposition.swift)

Separate code review and testing approved
`736702b9e51f4e0ff0489a340e8fcd2555bd70f7`. The host suite passed 96 tests
and four independent tests passed. The tester detected false completeness
and loss of explicit zero in disposable fault variants.
[Implementation checks](../../evidence/P5-01-manual-meal-nutrient-totals/implementation-checks.json)
· [Code review](../../evidence/P5-01-manual-meal-nutrient-totals/independent-review.json)
· [Independent test](../../evidence/P5-01-manual-meal-nutrient-totals/independent-test.json)

Draft UI, durable confirmation, corrections and provider processing retain
their acceptance scope. There is no data migration.
