# P0-05 fresh Python prerequisites handoff

The frozen revision `1081cc55931715acb8eda440fbc100b01afc9bae` ran all 525
candidates for six Python prerequisite sources. It recorded 500 kills and
25 survivors, a 95.238095% kill rate. There were zero timeouts, invalid
mutants or infrastructure outcomes. Six clean baselines passed with
49, 11, 21, 47, 7 and 21 completed methods. All survivors remain in the
[raw report](../../evidence/P0-05-python-prerequisites-fresh/results.json).

Independent evidence review by `/root/execution_review` and testing by
`/root/native_audit` were green on the exact source and report. They
independently matched all 525 unique candidates and 327 frozen input and
plan files to the Git revision. The tester repeated all six baselines,
reproduced the doctor exit check kill and the contract surrogate-boundary
survivor, and recomputed the fraction. The report SHA-256 is
`975e7020c92565a0b5eff1a49123f9308537cc1b82384a27bfdc27a091096021`.
[Independent test](../../evidence/P0-05-python-prerequisites-fresh/independent-test.json)

This is a component report with an incomplete phase scope. The planning
validator, map, native and Swift host inputs must be reconciled with the
full inventory, with independent approval and all P0 acceptance evidence.
