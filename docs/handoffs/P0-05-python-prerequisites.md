# P0-05 Python prerequisite mutation component

All five baselines passed, including 110 tests across the synthetic contract
validator, tool doctor, mutation runner, phase gate and Swift archive adapter.
The runner reported 449 kills out of 472 candidates (95.1271%), with 23
survivors and zero invalid, timeout or infrastructure classifications.
[Plan](../../config/mutation-plan.P0-python-prerequisites.json) · [Report](../../evidence/P0-05-python-prerequisites/mutations.json)

The independent reviewer matched the input inventory. The independent tester
matched all results and fingerprints, and replayed four collection errors
against clean imports. Those four changes caused the scripts to run their CLIs
during import. Preserve the distinction between runner classifications and
approved full-phase behavioral evidence. [Inventory review](../../evidence/P0-05-python-prerequisites/independent-review.json) · [Independent test](../../evidence/P0-05-python-prerequisites/independent-test.txt)

This campaign excludes the planning validator, implementation-map renderer
and Swift code. P0's whole-phase report and approvals remain pending. No data
or product migration applies.
