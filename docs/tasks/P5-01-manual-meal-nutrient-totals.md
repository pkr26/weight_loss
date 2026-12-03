# P5-01 manual meal components and nutrient totals

`P5-01-manual-meal-nutrient-totals` starts at `c7fb873` under D048. The lead
owns NutritionDomain. Independent code review and testing use the final
revision. This contributes to `food.components`, `food.nutrients`,
`food.manual_nutrient_edit` and Q-FOOD-04.

Model a manual component with stable identity, an entered name, positive
servings and optional energy, protein, carbohydrates and fat for its consumed
portion. Retain explicit zero and label an absent or partial total distinctly
for each nutrient. Use exact canonical addition, reject invalid values and
duplicate component IDs, and preserve entered energy independently of macros.
[Meal data contract](../data-and-sync.md#43-meals-nutrients-and-templates)
· [Quantity arithmetic](../handoffs/P4-01-manual-water-day-total.md)

Own the ProductCore manifest, NutritionDomain and tests, this brief, handoff,
evidence and coordinated ledgers. Test missing versus zero, a partially
known subtotal, explicit energy and overflow. Persistence, draft editing UI,
total overrides, unit conversion and providers remain with their owning
components. There is no data migration or clinical formula.
