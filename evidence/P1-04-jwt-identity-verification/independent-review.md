# P1-04 JWT identity primitive: independent security review

**Result: GREEN for the bounded source revision below.** The reviewer inspected source and checked JavaScript end-anchor behavior in V8; no JWT suite, network request or integration test was run by the reviewer.

The implementation accepts only an out-of-band trusted P-256 public verification key and ES256, restricts protected header names, checks canonical compact encoding and raw JSON duplicate keys, and uses the pinned `jose` library for signature and registered-claim verification. It requires issuer, audience, expiry, subject and session ID, checks integer temporal inputs, and returns only the subject and session ID after verification. Its public error is generic and does not deliberately retain library errors or untrusted claims. The dependency has an exact npm version, frozen integrity lock and documented MIT license.

The source tests include synthetic signature/key and algorithm failures, malformed or duplicate headers/claims, temporal boundary and type failures, audience forms and sensitive canaries. The separate tester must execute and independently extend these checks on the exact revision. The deliberately narrow UUID spelling, header and timestamp rules still require compatibility evaluation against the actual provider. Verified JWT identity is not evidence of a live, nonrevoked session, account generation, resource ownership or purpose consent; no endpoint, JWKS fetch, rotation, database or production authorization is implemented.

An initial review message incorrectly alleged that the JavaScript `$` anchor accepted trailing line terminators without multiline mode. A direct V8 check rejected those cases; the message was withdrawn. Independent negative testing remains appropriate.

| File | Reviewed SHA-256 |
| --- | --- |
| `backend/supabase/functions/_shared/verify_identity.ts` | `8c3bf39cecd3e149cd72b790a36300985d0e6cd2612b5c235d02429fe09ed7d4` |
| `backend/supabase/functions/_shared/verify_identity_test.ts` | `0581f893c3d4c0dd8f7d0922d0b6da4f3d005a51082d91b52e22b3ff8ff6fd85` |
| `backend/supabase/functions/_shared/raw_json.ts` | `7126edf1c495ff8becb23950806151808fab1cc4730048f6cbcb33e7a8a613f0` |
| `backend/deno.json` | `24ba2eb5ba7a395669c92990e18cf8b10486c26a83da946c116f368ee7d3900a` |
| `backend/deno.lock` | `8d1805f71c09e87e612eee1b585055773e765a0bc5ee861bb892964bafcac92e` |
| `backend/THIRD_PARTY.md` | `79f35dce6d21be9964d7be877dd5f9650c6829174c6ef69a813ef686936cd1b2` |
| `backend/licenses/jose-6.2.18-MIT.txt` | `8078b0829d6c3e9ecde2f003e1966e4cad3efc6e7a640efbab0313cc166b1af1` |
| `backend/supabase/functions/_shared/README.md` | `2eba6ed9d2e1add399d6af588551e677d398a6a270285eded75cd3b11792173d` |
