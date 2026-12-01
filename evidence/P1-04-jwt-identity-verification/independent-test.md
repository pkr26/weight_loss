# P1-04 JWT identity verification: independent test

**Verdict: GREEN for the reviewed, synthetic identity-verification primitive.** In a frozen backend copy, the pinned offline Deno implementation suite passed 5/5, and a separate generated-key harness passed 68 accept/reject probes. The harness created its own ephemeral P-256 keys and signed compact tokens directly with Web Crypto rather than the verifier's JOSE library. It did not use a real token, account, service key or network access. Neither Deno invocation was granted network permission.

The independent cases verified valid signatures and minimal immutable identity results; wrong signing and configuration keys; signature mutation; `none`, RS256 and HS256 algorithm confusion, including a genuine HMAC made with the EC public key bytes as its secret; protected-header rejection; duplicate and escaped-equivalent header and payload names; nested duplicates; malformed and noncanonical compact/base64url forms; and oversized input. They also checked exact issuer/audience behavior, bounded audience arrays, expiry and not-before boundaries, future issued-at, invalid temporal types/ranges, malformed subject/session IDs, and trailing LF, CR, CRLF, U+2028 and U+2029 on both IDs.

Every rejected independent case produced the same `InvalidIdentityTokenError` message with no cause, and the canary checks found neither the raw token nor a private test marker in its string, stack or cause. Missing, invalid and private key configuration and invalid clocks were rejected. The verifier's own suite provides additional malformed and numeric cases. [Full independent output](independent-test/adversarial-output.log) and [implementation-suite output](independent-test/implementation-tests.log) are retained.

## Reproduction

The tested snapshot is `/tmp/p1-jwt-independent/backend`; the independent harness is [independent_adversarial.ts](independent-test/independent_adversarial.ts). To reproduce, copy it next to `verify_identity.ts` inside a separate copy of the reviewed backend, then from that copy's backend directory run with the pinned, previously populated offline cache:

```sh
DENO_DIR=/tmp/wlp1-deno-jose /Users/tim/Library/Caches/weight-loss-dev-tools/deno/v2.9.8/unpacked/deno check --cached-only supabase/functions/_shared/verify_identity.ts supabase/functions/_shared/verify_identity_test.ts supabase/functions/_shared/independent_adversarial.ts
DENO_DIR=/tmp/wlp1-deno-jose /Users/tim/Library/Caches/weight-loss-dev-tools/deno/v2.9.8/unpacked/deno test --cached-only --no-prompt supabase/functions/_shared/verify_identity_test.ts
DENO_DIR=/tmp/wlp1-deno-jose /Users/tim/Library/Caches/weight-loss-dev-tools/deno/v2.9.8/unpacked/deno run --cached-only --no-prompt supabase/functions/_shared/independent_adversarial.ts
```

## Tested source hashes

| File | SHA-256 |
| --- | --- |
| `backend/supabase/functions/_shared/verify_identity.ts` | `8c3bf39cecd3e149cd72b790a36300985d0e6cd2612b5c235d02429fe09ed7d4` |
| `backend/supabase/functions/_shared/verify_identity_test.ts` | `0581f893c3d4c0dd8f7d0922d0b6da4f3d005a51082d91b52e22b3ff8ff6fd85` |
| `backend/supabase/functions/_shared/raw_json.ts` | `7126edf1c495ff8becb23950806151808fab1cc4730048f6cbcb33e7a8a613f0` |
| `backend/deno.json` | `24ba2eb5ba7a395669c92990e18cf8b10486c26a83da946c116f368ee7d3900a` |
| `backend/deno.lock` | `8d1805f71c09e87e612eee1b585055773e765a0bc5ee861bb892964bafcac92e` |
| `backend/THIRD_PARTY.md` | `79f35dce6d21be9964d7be877dd5f9650c6829174c6ef69a813ef686936cd1b2` |
| `backend/licenses/jose-6.2.18-MIT.txt` | `8078b0829d6c3e9ecde2f003e1966e4cad3efc6e7a640efbab0313cc166b1af1` |
| `backend/supabase/functions/_shared/README.md` | `2eba6ed9d2e1add399d6af588551e677d398a6a270285eded75cd3b11792173d` |
| Independent harness | `f31020cf17d469f4015ca1812bad083f86fcf87f6a0a3684236483319b644924` |

These tests do not verify live-session revocation, account state, consent, ownership, gateway authorization, production provider compatibility, JWKS fetching or key rotation. A verified identity by itself must not authorize private data access. The narrow profile still needs testing against the actual provider before integration.
