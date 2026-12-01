# P3-02 fasting session domain

The pure Swift session model supports explicit start, target changes and ending,
including early ending without requiring a reason. It preserves identity and
start, derives duration from timestamps and never ends solely on reaching a
target. Independent [review](../../evidence/P3-02-session-domain/independent-review.md)
and [tests](../../evidence/P3-02-session-domain/independent-test.md) passed,
including full host/iOS suites and a Watch simulator build.

This is not a live session feature, eligibility decision, persistence,
recommendation or physical-device result. The then-current fast.end wire shape
required an end reason; resolve that contract mismatch without blocking a safe
local stop or inventing a justification before integration.
