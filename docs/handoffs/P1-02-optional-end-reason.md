# P1-02 optional fast-end reason

Proposed fixture profile 0.4.0 allows `end_reason` to be omitted, while explicit
null and invalid values remain rejected. A no-reason stop can be encoded without
inventing a justification; previous valid payloads still pass. The property is
now optional in Swift, so existing nonoptional readers require adjustment. No
API is deployed and no transport adapter is implemented.

Independent [review](../../evidence/P1-02-optional-end-reason/independent-review.md)
and [testing](../../evidence/P1-02-optional-end-reason/independent-test.md)
passed across Swift, Python and the bundled canonical fixtures, including retry
parity and full host/iOS suites. Gateway, sync, authorization and phase gates
remain open. Earlier mutation evidence for changed contract inputs needs refresh.
