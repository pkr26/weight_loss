# P1-04 session-status policy: independent test

**Verdict: GREEN for the reviewed synthetic point-in-time session check.** A separate frozen backend copy passed the offline implementation suite (5/5) and an independent synthetic repository harness (51 cases). The harness used generated, non-sensitive identifiers and no database, provider or network access.

The independent harness accepted an exactly matching active session before its expiration and verified that the returned evidence is minimal and immutable. It rejected mismatched subject or session; missing, revoked, expired, disabled, deleted and unknown states; malformed fact types and records; invalid or out-of-range clocks and expirations; and expiration at the exact clock boundary. It confirmed the maximum supported expiry works immediately before its boundary. When the synthetic lookup advanced the clock through the expiry instant, the check denied the session after the lookup.

Additional checks rejected accessors, extra or symbol fields, unexpected prototypes, and a proxy that throws; a valid null-prototype fact record passed. Extra fields supplied on the structurally typed identity were not passed to the lookup. Synchronous and asynchronous repository errors, a throwing clock, and other failures were denied with the same data-free error and no attached cause; error strings and stacks did not contain the synthetic private canary or IDs. [Independent output](independent-test/adversarial-output.log) and [implementation-suite output](independent-test/implementation-tests.log) are retained.

## Reproduction

The tested copy was frozen at `/tmp/p1-session-independent/backend`. Copy [independent_adversarial.ts](independent-test/independent_adversarial.ts) next to `session_status.ts` in a copy of the reviewed backend, then run from the copied backend directory using the pinned offline Deno cache:

```sh
DENO_DIR=/tmp/wlp1-deno-jose /Users/tim/Library/Caches/weight-loss-dev-tools/deno/v2.9.8/unpacked/deno check --cached-only supabase/functions/_shared/session_status.ts supabase/functions/_shared/session_status_test.ts supabase/functions/_shared/independent_adversarial.ts
DENO_DIR=/tmp/wlp1-deno-jose /Users/tim/Library/Caches/weight-loss-dev-tools/deno/v2.9.8/unpacked/deno test --cached-only --no-prompt supabase/functions/_shared/session_status_test.ts
DENO_DIR=/tmp/wlp1-deno-jose /Users/tim/Library/Caches/weight-loss-dev-tools/deno/v2.9.8/unpacked/deno run --cached-only --no-prompt supabase/functions/_shared/independent_adversarial.ts
```

## Tested hashes

| File | SHA-256 |
| --- | --- |
| `backend/supabase/functions/_shared/session_status.ts` | `4b288186ed1f02a8524bfc381bbcd6ed35508f0d45ceebf7c34705897747d2f0` |
| `backend/supabase/functions/_shared/session_status_test.ts` | `514606fcb627e4c094865eb607babbaf9bf0a0bbe08840b4500ba0e0b71561ad` |
| `backend/supabase/functions/_shared/verify_identity.ts` | `8c3bf39cecd3e149cd72b790a36300985d0e6cd2612b5c235d02429fe09ed7d4` |
| `backend/supabase/functions/_shared/README.md` | `0c9f1d4faeb75c13ae43a5086a08dc16c5309a5ca3f44df9b622a68615ee6a71` |
| `backend/deno.json` | `24ba2eb5ba7a395669c92990e18cf8b10486c26a83da946c116f368ee7d3900a` |
| `backend/deno.lock` | `8d1805f71c09e87e612eee1b585055773e765a0bc5ee861bb892964bafcac92e` |
| Independent harness | `68ce68af51f98a32dd6a53f1f443cf7336a08192ed361230969ffa5d84540125` |

`VerifiedIdentity` is structurally typed and this check cannot establish that its caller actually verified a JWT. The injected repository's freshness and consistency were not established, and no actual repository or provider was tested. JWT expiry during the lookup is not checked by this policy. The result alone does not authorize access: a future sensitive operation must revalidate token freshness and atomically recheck current session/account, generation, ownership and consent. No endpoint, database authorization or production security claim follows from these tests.
