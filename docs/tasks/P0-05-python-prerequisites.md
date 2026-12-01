# P0-05 Python prerequisite mutation component

LEAD owns `config/mutation-plan.P0-python-prerequisites.json` and its component
reports. SYSTEM audits the inventory and QA independently verifies the tested
snapshot and results. Baseline is `43d46e1` with reviewed P0 worktree changes.

Refresh the four Python tool groups after the detached-approval change. Include
the Swift archive adapter and its full frozen fixture dependencies. Preserve
the previous plan and report. Record every candidate and outcome against the
exact hashes. A failed baseline, empty inventory, survivor, invalid result,
timeout or infrastructure fault must be visible. This component excludes the
planning validator, map renderer and all Swift code. P0 still requires its
complete reviewed inventory, and no migration is required.
