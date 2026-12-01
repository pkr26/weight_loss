# P3-02 sampled clock review latch

Build a small pure Swift 6 state machine over the reviewed clock observation
value. A sampled backward or before-start clock error must transition to a
review-required state retaining the last accepted observation; later samples
or target changes must not silently clear the warning or end a fast. Expose no
automatic correction or unreviewed recovery action. Invalid target/arithmetic
errors must not falsely assert a clock change, and rejected operations must
preserve meaningful prior state. No timestamp or health data may be logged.

This is a value-semantic domain foundation, not persisted state, UI or an
authorization boundary: a caller can discard/reconstruct values, so actual
integration must durably record and enforce the latch before protected work.
Forward jumps and unsampled/recovered rollback remain undetectable by wall
time alone. Test latching, repeated later observations and target changes,
input errors, explicit start, limits, no auto-end and no implicit recovery.
Independent review then separate tests required; P0/P1/P2/P3 and device gates
remain open.
