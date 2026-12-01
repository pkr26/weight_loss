# P1-04 JWT identity verification

A server-only primitive verifies synthetic ES256/P-256 JWT signatures with a
pinned JOSE library and explicit trusted key, issuer and audience, validates
required subject/session and temporal claims, rejects ambiguous JSON, and
returns a generic error on failure. It returns identity evidence only.

Independent [security review](../../evidence/P1-04-jwt-identity-verification/independent-review.md)
and [testing](../../evidence/P1-04-jwt-identity-verification/independent-test.md)
passed for the offline component, including 68 generated-key attack cases.
Live provider compatibility, key rotation, active-session revocation, account
state, generation, object ownership, consent and endpoint authorization remain
open. No real account or network service was used.
