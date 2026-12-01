# P1-04 live session status policy

Implement a narrow, server-only fail-closed policy that combines already
verified identity evidence with current session/account facts supplied by an
injected trusted repository. A session lookup must match the verified subject
and session identifier and reject missing, revoked, expired, disabled or
unavailable account/session state; validate the types and time bounds of
repository results. Repository failures must return a generic data-free denial.
Use deterministic synthetic fixtures and an injectable clock.

The result is evidence of a session check at an instant only. It does not
authorize an object, consent, account generation or future operation. Prevent
callers from confusing it with full authorization; require future endpoints to
recheck state in the same transaction as sensitive actions. No actual provider,
database adapter, endpoint or deployment is implied by the in-memory test
repository. Independently review and test mismatched identities, revocation,
expiry boundaries, unavailable/malformed data, race limits and privacy-safe
errors.
