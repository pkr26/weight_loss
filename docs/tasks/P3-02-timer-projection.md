# P3-02 deterministic timer projection

Implement a small Foundation-only Swift 6 fasting-timer projection in a
separate ProductCore domain module. Given recorded UTC start and observed
current instants, calculate elapsed time from those timestamps, not a running
background timer. Support an optional caller-supplied synthetic target and
report remaining/target-reached state without automatically ending a fast.
Reject or explicitly surface a clock that moves before the start; do not turn
missing/invalid data into zero or silently clamp clock skew. Guard arithmetic
overflow and preserve subsecond precision where applicable. This is pure domain
logic with synthetic inputs; it grants no eligibility, recommends no duration,
creates no live session or reminders, and is not connected to the app.

Independently review and test zero/positive elapsed, target boundary and
long-after-target behavior, clock rollback, timestamp/overflow edges, repeated
observations and time-zone/DST-independent behavior. Phase P3 and dependencies
remain open: actual start/end, persistence, safety policy, plans, accessibility
and real-device behavior are separate work.
