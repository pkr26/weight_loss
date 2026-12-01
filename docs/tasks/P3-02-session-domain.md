# P3-02 fasting session domain

Build a small Foundation-only Swift 6 state machine for an individual fasting
session using existing typed IDs and instants. Starting creates an active
session; an explicit end yields a completed interval, with duration derived from
recorded timestamps. An optional caller-supplied synthetic target may be
changed without replacing the session ID or start; reaching it never ends a
session automatically. Reject invalid time order, future end relative to the
observed clock, invalid or overflowing target values and an attempt to end an
already ended session. Support early user-chosen stopping without a target
requirement, penalty or justification.

Use synthetic inputs only and keep this pure domain component unconnected to UI
or persistence. It is not eligibility, clinical guidance, an automatic target,
a full session repository, overlap enforcement across records or notification
logic. Unknown eligibility must remain non-guidance in any later integration.

Independently review and test start/change/end, early stop, exact target boundary
without auto-end, identity/start preservation, duration from timestamps, clock
rollback and overflow, repeated end, and no mutation on rejection. P0/P1/P2/P3
phase gates and physical-device evidence remain open.
