# P1-04 session status policy

A server-only policy checks synthetic repository facts against verified identity
and a post-lookup clock. Missing, mismatched, revoked, disabled, expired,
malformed or unavailable facts fail closed with a data-free error. Its result
is only point-in-time evidence and never authorizes an operation.

Independent [security review](../../evidence/P1-04-session-status-policy/independent-review.md)
and [testing](../../evidence/P1-04-session-status-policy/independent-test.md)
passed, including 51 adversarial synthetic cases. No production session
repository, session freshness, JWT freshness after lookup, object/generation or
consent authorization, endpoint, or transaction-time recheck is implemented.
