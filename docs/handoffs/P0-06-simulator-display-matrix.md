# P0-06 simulator display matrix

Release ran with system Light and Dark on an iPhone 13 mini and iPhone 18
Pro Max, iOS Simulator 27.2 (24B8117), using Xcode 27.2 build 27B52. All
four independent checks passed. The implementation run also passed both
compact cases. The tests exercised the largest text category, a 44-point
minimum target on both axes, full viewport containment, the full accessible
label and activation of the synthetic End task.

Code review by `/root/execution_review` and independent testing by
`/root/native_audit` were green on
`fdaefd6d0697c9dc32a1b7f1c9ee21ea160446f0`. The independent tester verified
the installed Release app and actual simulator theme. Dark geometry was
316.67 × 139.33 points on the compact simulator and 399.67 × 77.33 on the large
simulator. Both frames fit their respective viewports.
[Independent matrix](../../evidence/P0-06-simulator-display-matrix/matrix.json)

P0-NAV-12 still needs its remaining appearance, typography and localization
variants. P0-NAV-14 and the moderated participant study retain their own
criteria. All physical checks remain pending at P10-03.
