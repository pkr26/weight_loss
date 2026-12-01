# P0-05 browser mutation evidence admission

The mixed gate now validates the interactive map's source and runner hashes,
pinned Chrome version, candidate anchors and actual browser result receipts.
It requires completed named assertions and rejects syntax, process and
scope errors. The P0 approval policy requires the browser profile alongside
Python and Swift. The combined threshold and detached approval remain
separate from component checks.

Independent code review by `/root/execution_review` and testing by
`/root/native_audit` were green on
`32694c9957de4c1be09824540376600159c1d005`. All 227 Python tests passed.
The independent frozen Chrome run passed 1,140 baseline checks and all 20
mutants failed their intended named assertions. Its report SHA-256 is
`619185c32435722e24ae30be08bc31de1aa4eea4cf059919bd099475a5a48e7a`.
The tester confirmed that impossible counts, stale inputs, missing profiles
and a combined rate of exactly 95% do not qualify.
[Independent test](../../evidence/P0-05-browser-mutation-admission/admission-verification.json)

This qualifies the browser evidence path. P0 still requires the complete
phase inventory, actual mutation reports and mandatory acceptance.
