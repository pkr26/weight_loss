# P0-05 focused known-zero mutation retest

LEAD owns this D033 component on `e8af672`. It qualifies two candidate
observations in the required native inventory. It has no product requirement
IDs or migration impact. Separate independent code review and testing are
required for the launch preflight and the completed evidence.

Use verified MutantKit 1.3.2 and Xcode 27.2 build 27B52 with the current
prototype tree. Generate a full plan and match all 67 points. Select
`mut_3c3330c3b4cfe423` and `mut_f3d452eac2dfb954` in order for a focused
run. Both change the known-zero copy. Use the existing Debug Data Status
test, one isolated worker, an owned iPhone 17e at iOS 27.2 build 24B8117,
system Light, normal contrast and standard Dynamic Type. Bind exact config,
source, test and tool inputs before launching with the tool's health guard.

Require a passing stock test and a separate named value-versus-missing
failure on both the primary and repeat mutant runs before giving either
candidate kill credit. Require the pristine control to pass, and preserve
the original ambiguity if picker snapshots, process state or assertion
source remain unresolved. Keep setup, logs, result bundles and owned seed
cleanup. Leave the complete phase score and approval unset.

The owned paths are this brief, matching handoff, evidence folder and the
status and backlog ledgers. Application source, test source and the complete
inventory remain the inputs of this check.
[Native inventory](../handoffs/P0-05-refreshed-native-inventory.md)
· [Original assertion behavior audit](../handoffs/P0-05-native-assertion-behavior.md)
