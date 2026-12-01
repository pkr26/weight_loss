# P0-05 mixed mutation admission regressions

The lead owns the gate evidence tests. The baseline is `7ae1d46`. Separate
independent code review and testing cover the same final revision.

The frozen prerequisite round contained 16 survivors in `scripts/phase_gate.py`.
Exercise one failed invariant at a time so an unrelated blocker cannot mask it.
Cover Swift report and inventory bindings, unique configuration inputs and tool
identity. Cover browser profile, completion, baseline, viewer and outcome
consistency, plus point identity. Confirm the gate admits a completed browser
survivor when the full aggregate still satisfies the threshold.

Use the existing synthetic mixed-report fixtures. Run the clean test suite and
the actual Python AST runner against the complete phase gate source inventory.
Retain every mutation result and compare the 16 original surviving points on the
unchanged source. No phase state, approval, operator or scope changes are in this
component. The complete mixed phase result remains separate.
