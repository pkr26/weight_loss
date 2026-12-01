# P2-01 V3 reset-intent status

The V3 lifecycle can inspect protected reset markers under the locator, V3
owner and inner repository locks without opening SQLite or changing stored
files. The observation distinguishes an absent intent marker, a recorded
operation and a pending marker requiring review. Independent
[review](../../evidence/P2-01-v3-reset-status/independent-review.md) and
[testing](../../evidence/P2-01-v3-reset-status/independent-test.md) passed for
this narrow scope. ProductData regressions passed 84/84 on the host and 88/88
on the simulator, with additional cross-process, crash and preservation tests.

The result can become stale immediately after the locks are released. It does
not authorize cleanup, prove database integrity, prevent rollback, erase data
or cover V2 and other flows. App integration and physical-device behavior
remain open.
