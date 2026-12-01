# P2-01 fresh V3 reset-intent gate

The fresh-only V3 repository wrapper holds its owner lease for its lifetime and
serializes reset intent with its own reads and writes. Once intent is durably
accepted, those operations are refused. Independent
[review](../../evidence/P2-01-fresh-v3-reset-gate/independent-review.md) and
[testing](../../evidence/P2-01-fresh-v3-reset-gate/independent-test.md) passed
for this bounded component. Full ProductData tests passed 74/74 on the host and
78/78 in the simulator; separate testing exercised actor interleavings, process
locks, crash/relaunch, protection checks and preservation of V2 data.

This gate applies only to this new repository wrapper. It does not migrate or
fence V2 stores or other data flows, erase data, prevent backup rollback or
establish server-side reset. It is not integrated into the app. The caller
must currently retain the generated workspace ID to reopen the store; a
durable workspace locator remains an open prerequisite.
