# P0-06 system Dynamic Type

Independent review by `/root/execution_review` and independent testing by
`/root/native_audit` were green on `43ef19277d8f4f5fa95825b441c3e7ac6a0aa67d`.
The Release matrix passed 23 checks on the compact iPhone 13 mini with iOS
Simulator 27.2 (24B8117), system Light and normal contrast. It covered four
largest-text routes, seven standard-size routes and 12 system text sizes.
[Review](../../evidence/P0-06-system-dynamic-type/independent-review.json)
· [Matrix](../../evidence/P0-06-system-dynamic-type/matrix.json)

Extra Small initially exposed a 31-point End target. A 44-point minimum now
applies to the label. At every setting the End control fit in the viewport,
exposed the correct accessible label and responded without scrolling. The
smallest dimensions observed were 127 × 58 points. The tester queried
the system text setting before and after each case.
[Initial failure](../../evidence/P0-06-system-dynamic-type/extra-small-before-fix.json)

The largest routes verified Data Status and its queue and acknowledgment
boundaries, Food alert cancellation and draft retention, one challenge attempt
shared across Explore and Me, and optional Meds removal and recovery. The
earlier failed route, picker and alert attempts remain in the evidence folder.
[Data Status behavior](../../evidence/P0-06-system-dynamic-type/largest-data-status-behavior.json)
· [Food behavior](../../evidence/P0-06-system-dynamic-type/largest-food-behavior.json)

The first standard run was interrupted after nine 60-second XCTest UI-idle
waits. Its partial result is unscored. A fresh dedicated simulator passed the
entire seven-route group using byte-identical Release binaries. Separately, a
lead diagnostic ran an existing Debug-only forced appearance test in Release
and failed its appearance assertions. The lead replay in Debug passed on the
intermediate revision `95770f2`. The completed independent Release matrix
used actual simulator settings.
[Interrupted result](../../evidence/P0-06-system-dynamic-type/standard-interrupted-summary.json)
· [Successful retry](../../evidence/P0-06-system-dynamic-type/standard-retry-summary.json)

P0-06 still requires further simulator variants and reviewed moderated tasks.
Native mutation qualification requires a fresh complete run for the changed
view and test suite. Physical-device checks remain pending at P10-03.
[Deferred checks](../deferred-device-verification.md)
