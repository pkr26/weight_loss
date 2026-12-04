# P5-02 offline manual Food draft

The shared Food draft now accepts named food items, servings and optional
nutrient amounts. It shows exact totals and distinguishes known zero,
unknown amounts and partial subtotals. The draft uses the active decimal
separator, keeps its contents across supported entry routes, clears on
confirmed discard and hides its contents when the scene is inactive.
[Food draft editor](../../frontend/Packages/ProductFeatures/Sources/FoodFeature/FoodDraftEditor.swift)
· [Draft validation](../../frontend/Packages/ProductFeatures/Sources/FoodFeature/FoodDraft.swift)

Implementation, independent code review and independent testing passed on
`44209f326a0cad8411862e7db46df6cd03665268`. Both ProductFeatures host runs
passed 13 tests. Three additional independent probes passed. Separate
iPhone 17e simulators each passed the four selected Food cases. Both app
builds carried all 32 FoodFeature localized strings. Raw results are
retained locally under `raw`.
[Implementation checks](../../evidence/P5-02-offline-manual-food-draft/implementation-checks.json)
· [Code review](../../evidence/P5-02-offline-manual-food-draft/independent-review.json)
· [Independent test](../../evidence/P5-02-offline-manual-food-draft/independent-test.json)

The draft stays in memory for the app session. The next meal flow needs a
protected repository for confirmation and history. There is no schema
migration. The combined foundation check stopped in ProductData while the
host was locked. Earlier standalone storage tests passed 90 cases, and the
standalone pinned Deno check passed 29 cases on the push candidate.
[Protected-write probe](../../evidence/P5-02-offline-manual-food-draft/prepush-protection.txt)
