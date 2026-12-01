# P1-04 verified token identity primitive

Implement an isolated backend identity-verification primitive for synthetic
Supabase-style JWTs using an established, exact-version-pinned JOSE library
and Web Crypto, with lockfile and license/source metadata. No custom
cryptographic protocol. Verify only an explicitly configured asymmetric
algorithm and trusted public key, issuer, audience, expiry, user subject and
session ID, with bounded input and generic data-free errors. Reject algorithm
confusion, ambiguous/duplicate decoded JSON keys, malformed tokens and missing
or mismatched required claims. Inject trusted key and time for deterministic
negative tests; never derive trust configuration from the token.

The result is verified identity evidence only: a valid JWT does not prove a
live nonrevoked session, ownership, account/generation state or consent, and
must not authorize a route by itself. No endpoint, network key fetching, live
account, service key or production deployment is in scope. Document key rotation
and provider compatibility as future integration work. Independently review
security and test generated synthetic signing keys, expiration, algorithms,
issuer/audience, malformed inputs and privacy-safe errors.

References: https://supabase.com/docs/guides/auth/signing-keys and
https://datatracker.ietf.org/doc/html/rfc8725.
