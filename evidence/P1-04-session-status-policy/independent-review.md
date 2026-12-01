# P1-04 session-status policy: independent security review

**Result: GREEN for the bounded source revision below.** The reviewer inspected source only; no tests, database operations or network requests were run by the reviewer.

The policy requires canonical-shaped subject and session IDs, passes a minimal frozen identity to an injected trusted lookup, and accepts only exactly shaped data properties whose subject/session match and whose account and session states are explicitly active. It samples a bounded integer clock after the asynchronous lookup and rejects expiry at or before that time. Missing, malformed, revoked, expired, exceptional or mismatched results produce a generic denial without retaining the source error. The result is minimal, immutable point-in-time status evidence.

The source tests cover matching facts, malformed inputs, mismatches, revocation, expiry equality, delayed lookup, failing dependencies and sensitive canaries. An independent tester must run and extend these checks on this exact revision.

The `VerifiedIdentity` type is structural: only a trusted caller can ensure it came from the JWT verifier. The repository's freshness and consistency are contractual and no real repository is implemented. The identity object does not retain token expiry; a token can expire while the lookup runs. The eventual protected operation must revalidate token freshness and atomically recheck live session/account, generation, ownership and purpose consent. This preflight is not authorization and establishes no endpoint, database adapter, provider or production security behavior.

| File | Reviewed SHA-256 |
| --- | --- |
| `backend/supabase/functions/_shared/session_status.ts` | `4b288186ed1f02a8524bfc381bbcd6ed35508f0d45ceebf7c34705897747d2f0` |
| `backend/supabase/functions/_shared/session_status_test.ts` | `514606fcb627e4c094865eb607babbaf9bf0a0bbe08840b4500ba0e0b71561ad` |
| `backend/supabase/functions/_shared/verify_identity.ts` | `8c3bf39cecd3e149cd72b790a36300985d0e6cd2612b5c235d02429fe09ed7d4` |
| `backend/supabase/functions/_shared/README.md` | `0c9f1d4faeb75c13ae43a5086a08dc16c5309a5ca3f44df9b622a68615ee6a71` |
| `backend/deno.json` | `24ba2eb5ba7a395669c92990e18cf8b10486c26a83da946c116f368ee7d3900a` |
| `backend/deno.lock` | `8d1805f71c09e87e612eee1b585055773e765a0bc5ee861bb892964bafcac92e` |
