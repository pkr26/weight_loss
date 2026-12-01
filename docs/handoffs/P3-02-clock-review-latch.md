# P3-02 clock review latch

The pure value-semantic latch retains the last accepted clock observation and
requires review after a sampled backward or before-start value. Later samples
or target changes cannot silently clear that returned warning. Independent
[review](../../evidence/P3-02-clock-review-latch/independent-review.md) and
[testing](../../evidence/P3-02-clock-review-latch/independent-test.md) passed,
including 2,211 observation pairs.

Integration must bind and persist the warning to the correct workspace/session
and keep safe stopping immediately available even with uncertain end time.
This pure value can be reconstructed or discarded; it does not detect forward
jumps or rollback that recovers between samples. UI, persistence, recovery,
clinical policy and physical-device evidence remain open.
