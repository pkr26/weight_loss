# P3-02 stateful clock observation

Add a small Foundation-only, value-semantic timer-observation component that
retains the previous observed instant and detects a subsequent backward wall
clock change, even when both observations are after the recorded start. Do not
silently clamp or rewrite timestamps, auto-end a fast, invent elapsed time or
automatically accept a new clock. A rejected observation must leave the prior
state unchanged and expose a safe review-needed outcome without logging health
values. Preserve existing target and timestamp arithmetic semantics.

This is pure synthetic domain logic; it is not a persistence, UI, reboot,
notification, eligibility or clinical feature. Explicitly document limits:
forward jumps and backward jumps that recover before the next observation
cannot be detected by wall-clock samples alone; monotonic-clock/reboot policy
and user recovery UX are later work. Test repeated/equal/increasing values,
backward changes still after start, before start, target thresholds, range
boundaries, and immutability on rejection. Independent review then separate
testing required; all prior phase/device gates remain open.
