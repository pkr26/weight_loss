# P2-01 fresh V3 workspace lifecycle

The protected lifecycle records creation before creating a fresh V3 workspace,
then publishes its identity-bound locator before returning the repository.
Reopening requires that same binding. Partial creation and orphaned roots are
preserved and refused; production callers cannot bypass the lifecycle through
the direct V3 initializer. Independent
[review](../../evidence/P2-01-v3-workspace-lifecycle/independent-review.md) and
[testing](../../evidence/P2-01-v3-workspace-lifecycle/independent-test.md)
passed for this scope. ProductData tests passed 79/79 on the host and 83/83 in
the simulator, with independent crash/relaunch, contention and preservation
checks.

The lifecycle does not migrate or fence V2, recover an orphan, prevent rollback
of an older sandbox snapshot, erase data or establish physical-device
protection. It is not yet integrated into the app. Those guarantees and the
full P2 phase remain open.
