# P2-01 experimental reset-intent journal

This isolated journal records a protected, workspace- and device-bound local
reset intent using an opaque operation ID. It rejects uncertain or malformed
state and serializes recording with the existing repository lease. Independent
[review](../../evidence/P2-01-experimental-reset-intent/independent-review.md)
and [testing](../../evidence/P2-01-experimental-reset-intent/independent-test.md)
passed for this bounded component: 67 host and 71 simulator tests, plus
independent process races and nine actual kill/relaunch boundaries.

The journal is **not an erasure fence**. The existing repository can still be
opened after intent is recorded, and a live repository owner prevents a
separate process from recording until it releases its lease. No reset,
deletion, recovery cleanup, server generation rotation or health-data
readiness is established. Safe migration, authoritative enforcement, stale
device and restored-state handling, and physical-device behavior remain open.
