# P3-06 standalone fasting correction view

The standalone view presents local date and time fields, named time zone and
explicit offset choices, validates a proposed correction and allows cancel or
confirmation. It checks caller revision and discards stale asynchronous
results. Clock review blocks correction while keeping End visible when any fast
is active. Independent
[review](../../evidence/P3-06-correction-view/independent-review.md) and
[testing](../../evidence/P3-06-correction-view/independent-test.md) passed.
The independent simulator suite passed 12 UI tests, plus host and iOS package
checks and an iOS Release build. The tester inspected large-text screenshots
showing the full clock warning and pinned End together.

The view emits a proposal rather than saving it. It is not integrated into the
app, and durable persistence, actual Reduce Motion behavior and physical-device
VoiceOver remain unverified. The caller must revalidate its revision, current
history and clock authorization when committing a proposal.
