# P3-02 deterministic timer projection

A Foundation-only domain projection derives elapsed time from recorded start and
observed timestamps, supports an optional caller-provided target and reports
target progress without ending a session. It rejects observations before start
and invalid/overflowing target values. It does not recommend durations, grant
eligibility or create a live fast. A stateless projection cannot detect every
backward clock adjustment.

Independent [review](../../evidence/P3-02-timer-projection/independent-review.md)
and [targeted tests](../../evidence/P3-02-timer-projection/independent-test.md)
passed, including a 1,000-case oracle, iOS simulator and Watch build. The full
iOS package suite failed because existing contract fixture files were not
bundled in the simulator; that test infrastructure failure remains open. P3
tracking, persistence, eligibility and physical-device evidence remain open.
