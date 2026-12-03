# P0-05 known-zero assertion replay

`P0-05-known-zero-assertion-replay` starts at `63f3639`. The lead owns the
focused XCTest and replay evidence. Separate independent code review and
testing assess one revision. This component serves P0-05 and adds no product
requirement verification or data migration.

Add a Debug test that starts from Missing, chooses Explicit known zero using
the native picker and checks its distinct recorded-zero explanation as the
last step. Preserve the longer Data Status regression for Pending and the
remaining states. The prior run reached the desired assertion but also failed
another picker step. Its raw repeat bundles were unavailable for attribution.
[Previous retest](../handoffs/P0-05-native-known-zero-retest.md)

Compare all 67 current candidate objects with the reviewed inventory. Use the
pinned MutantKit 1.3.2 `reproduce` splice for the two known-zero IDs and run
the isolated test on fresh iPhone 17e, iOS 27.2 with pinned Xcode 27.2. Build
each variant once and preserve both `test-without-building` results. Confirm
the stock test passes, both runs of each mutant fail at the specific known-zero
assertion, and each repeated run reuses identical build products. Keep the
longer stock regression in the same check. Classify this as bounded direct
replay evidence. Complete phase mutation admission requires its own reviewed
bridge and full inventory. [Execution sequence](../phase-execution.md)

Owned paths are the prototype XCTest, this brief, coordinated status/backlog
and generated map, and this component's handoff and evidence. Run only on
owned simulator instances with synthetic study data.
