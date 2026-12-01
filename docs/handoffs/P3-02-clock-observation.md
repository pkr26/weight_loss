# P3-02 sampled clock observation

The pure observation value detects a sampled backward wall-clock change, even
when both samples are after the recorded start, and leaves its previous value
unchanged on error. Independent [review](../../evidence/P3-02-clock-observation/independent-review.md)
and [testing](../../evidence/P3-02-clock-observation/independent-test.md) passed,
including 2,145 sample pairs and full host/iOS suites.

The value does not itself latch a warning: integration must pause ordinary
operations pending a separate recovery decision. Forward jumps and backward
changes that recover between samples are not detectable from sampled wall time
alone. Persistence, reboot, monotonic clock and UI policy remain open.
