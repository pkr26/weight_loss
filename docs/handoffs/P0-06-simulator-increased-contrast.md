# P0-06 simulator Increase Contrast handoff

The largest-text End interaction passed in system Light and Dark with
Increase Contrast enabled on iPhone 17e, iOS Simulator 27.2 (24B8117).
Both implementation runs and both independent Release runs passed.
The system appearance and contrast settings were queried before and
after each run.

Independent code review by `/root/execution_review` and testing by
`/root/native_audit` were green on
`bd54165f7f8fd4cc177e7f3be3059e555823aa2b`. End fit in the visible viewport,
met the 44-point minimum, exposed the full accessible label and reached
the synthetic End notice. The Dark End action measured 316.67 × 139.33
points inside a 390 × 378.33-point viewport.
[Independent matrix](../../evidence/P0-06-simulator-increased-contrast/matrix.json)

This is interaction evidence with the simulator setting enabled.
Quantitative contrast, the remaining native protocol, moderated tasks
and all physical-device checks retain their separate evidence.
