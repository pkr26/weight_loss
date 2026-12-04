# P5-02 offline manual Food draft

`P5-02-offline-manual-food-draft` starts at `dea8aa3` under D048. The lead
owns the native draft. Separate code review and independent testing use one
final revision. This advances manual entry, components and nutrient review
in Q-FOOD-04 and the P5 food flows.

Keep one in-session draft across Today, Add and the Food URL. Let guests enter
named food items, positive servings and optional energy, protein, carbohydrate
and fat amounts. Parse the current locale's decimal separator without accepting
grouping or rounding. Use the existing NutritionDomain to preview distinct
missing, partial and complete totals. Nutrients describe the consumed
portion. Keep retains input and confirmed discard clears the entire draft.
Hide the note, items and preview when the scene is inactive.
[Food data contract](../data-and-sync.md#43-meals-nutrients-and-templates)
· [Manual nutrient totals](../handoffs/P5-01-manual-meal-nutrient-totals.md)
· [Existing Food routes](../handoffs/P1-03-food-draft-deep-link.md)

Own FoodFeature, its tests, the app route bindings, XcodeGen configuration and
native test. Verify manual input, decimal comma, zero versus missing, invalid
amounts, item removal and draft restoration. Durable confirmation uses the
future protected meal repository. There is no schema or data migration.
