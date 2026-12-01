# P0-05 native comeback choice handoff

The new XCUITest proves the synthetic break keeps the small-step action
hidden until the user explicitly chooses it. It also exercises the preview
wording and confirms that the action opens the food draft. Implementation
checks passed 2 of 2 native cases and all 46 host scenarios with 80,644
assertions. Separate [independent verdicts](../../evidence/P0-05-return-choice-mutation/independent-verdicts.md)
passed on the same revision and reproduced two targeted native assertion kills.

The original 66-candidate report remains unresolved and must be rerun on the
final native revision with qualifying evidence. This change affects synthetic
test coverage only. There is no product or migration change.
