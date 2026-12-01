# P0-06 data status interaction timing

An earlier baseline captured the Data Status disclosure still closed after a
tap landed at its previous position. The test now waits for the hittable frame
to settle and fails with a recorded trace if it cannot settle within its bound.

Independent review passed. The separate tester passed three Data Status runs
and one adaptation flow on a fresh iPhone 17e simulator. The retained traces
show motion settling before the tap. [Review](../../evidence/P0-06-data-status-race/independent-review.json) · [Independent test](../../evidence/P0-06-data-status-race/independent-test.txt)

The revised test must be included in the full mutation campaign. Prior baseline
failures and their hierarchy remain recorded.
