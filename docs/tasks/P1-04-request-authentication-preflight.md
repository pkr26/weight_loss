# P1-04 request authentication preflight

`P1-04-request-authentication-preflight` starts at `0f6eef7` under D048.
The lead owns the backend authentication boundary. Separate security review
and testing use its final revision. This contributes to P1-04 and SEC-009.

Read one bounded Bearer JWT from the request's Authorization header. Verify
it with the existing trusted key profile and check current account and session
state through the existing repository port. Recheck signed token expiry at
the same post-lookup instant as session expiry. Deny malformed input, expired
tokens, unavailable state and a clock regression with a generic error.
The session repository receives only the validated subject and session IDs.
[HTTP Bearer header](https://www.rfc-editor.org/rfc/rfc6750#section-2.1)
· [Session policy](../../backend/supabase/functions/_shared/README.md)

Own the shared verifier, request preflight and tests, the offline suite
selection and reference, this brief, handoff, evidence and coordinated
ledgers. Verify bounds, duplicate headers, bad signatures, revoked sessions,
expiry during lookup, error privacy and body preservation using synthetic
fixtures. Actual provider validation, endpoint behavior, operation-time
authorization and transactional storage remain separate. No data migration
is required.
