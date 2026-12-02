# P0-07 current implementation map projection

The regenerated map incorporated the current P0-05 and P0-06 blocker
and evidence metadata. The HTML outside the embedded JSON is
byte-identical, and repeated rendering produces the same map. It
shows P0 blocked and reconciles 11 phases, 63 packages, 79
screen and surface IDs, and 196 verification registry entries.
[Projection](../../evidence/P0-07-current-map-projection/projection.json)

Independent code review and testing were green on
`1a54c4f0bb6552d4ce106f82de52fbbb8b7e330d`. The initial review flagged
three mutated renderer errors with no explicit assertion failure.
The corrected tests assert that valid multiline data and canonical
source files render successfully. The fresh campaign has 21 named
renderer failures. Pinned Chrome passed 1,140 baseline checks and
recorded 20 named DOM failures. Both component inventories have zero
survivors, invalid outcomes, timeouts or infrastructure failures. The
whole-phase score is unset.
[Renderer report](../../evidence/P0-07-current-map-projection/renderer-mutations.json) ·
[Browser report](../../evidence/P0-07-current-map-projection/browser-mutations.json)

The independent tester also passed the structural validator, 247
Python tests and 14 policy tests. The initial reports remain on
revision `e62cebdbc7564b54dede233df8d1606e9c92a72f`.
[Final review](../../evidence/P0-07-current-map-projection/independent-review.json) ·
[Final test](../../evidence/P0-07-current-map-projection/independent-test.json) ·
[Initial review](../../evidence/P0-07-current-map-projection/initial-review.json) ·
[Initial test](../../evidence/P0-07-current-map-projection/initial-test.json)
