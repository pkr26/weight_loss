# P0-07 current implementation map projection

The lead owns this component. Baseline `6f446bf`. Regenerate the
implementation map from the canonical status, backlog, screen,
security and quality sources. Verify that only the embedded JSON
changes, that it matches the current projection, and that repeat
rendering produces the same bytes.

Run the complete renderer and browser mutation inventories for the
same projection. Retain each result and its actual input fingerprint.
Require passing unmutated tests and named behavioral assertions for
kills. Record survivors, invalid cases and infrastructure failures
under their observed classifications.
[Renderer scope](P0-07-map-regressions.md) ·
[Browser scope](P0-07-browser-map-mutation.md)

Obtain an independent code review and a separate independent test on
the same final revision. The map records the current P0 gate and
package state. Whole-phase mutation admission remains a separate gate.
