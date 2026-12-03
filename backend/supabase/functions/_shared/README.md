# Raw JSON boundary

`parseRawJson` accepts UTF-8 bytes and returns a lossless JSON value tree. It
rejects duplicate decoded object names, unpaired surrogates, malformed UTF-8,
invalid JSON and fraction/exponent tokens that convert to non-finite IEEE-754
values. Plain integer tokens have a maximum of 1,024 digits, excluding a minus
sign, and are retained without conversion for later schema-bound checks. This is
a proposed predeployment raw-wire limit. Member names are compared by their
exact decoded Unicode scalar sequences; no normalization is applied. Object
results have null prototypes.

Every JSON number is a `RawJsonNumber` containing its original `lexeme`. Do not
use `JSON.stringify` as a wire encoder for this tree, and do not treat its
tokens as validated business values. Endpoint schema code must explicitly
validate numeric form, range and precision before converting. In particular,
integer revisions must not be converted to JavaScript `number` when doing so
would lose precision. This parser implements no endpoint or authorization.

The current maximum of 512 KiB applies to the supplied byte array; root depth is
zero and each object value or array element adds one, with a maximum of 64.
These limits are provisional. `readJsonBody` enforces the same byte limit while
consuming a fresh `Request.body` and then passes the bytes to `parseRawJson`.
It counts delivered bytes without relying on `Content-Length`. Overflow returns
413 and cancels the reader. Invalid or unreadable input returns 422. Failures
contain only `ok` and `status`. Callers supply the safe HTTP error envelope,
endpoint validation, authorization and request deadlines. Invoke this reader
before any middleware consumes or buffers the body.

Offline local checks, using the pinned Deno version in the repository lock:

```sh
deno check --no-config --cached-only supabase/functions/_shared/{raw_json,read_json_body}{,_test}.ts
deno test --no-config --cached-only --no-prompt --allow-read=../Contracts/v1/fixtures/fast-end.json supabase/functions/_shared/{raw_json,read_json_body}_test.ts
```

# Verified JWT identity primitive

`verifyIdentity` validates a bounded compact JWT with an out-of-band trusted
P-256 public key and exactly ES256. It requires `typ: JWT`, an exact configured
issuer and audience, integer NumericDate `exp`, lowercase canonical UUID-shaped
`sub` and `session_id`, and a trusted injected clock; `iat` and `nbf`, if
present, must be valid integer NumericDates. It accepts an audience string or a
bounded array of strings containing the configured audience. It rejects
unsupported protected header members, duplicate decoded JSON names at any
depth, noncanonical base64url, and malformed or oversized tokens. Its single
error is generic and includes no token, claim, key or library cause. The output
contains only the verified subject and session ID.

This is a deliberately narrow synthetic profile: acceptance of provider tokens,
UUID spelling, required `typ`, and temporal restrictions must be checked against
the configured provider before integration. Public keys, issuer, audience and
clock must come from trusted server configuration, never the token. A verified
identity does **not** prove a live session, current account/generation, ownership,
consent or authorization. No endpoint, JWKS fetch, key rotation, revoked-key
handling or production provider integration is implemented. JWT validation
requirements and asymmetric signing options are described in [RFC 8725](https://datatracker.ietf.org/doc/html/rfc8725) and [Supabase signing keys](https://supabase.com/docs/guides/auth/signing-keys).

From `backend/`, with Deno 2.9.8 and the dependency cached:

```sh
deno check --cached-only --frozen supabase/functions/_shared/verify_identity.ts supabase/functions/_shared/verify_identity_test.ts
deno test --cached-only --frozen --no-prompt supabase/functions/_shared/verify_identity_test.ts
```

# Live session status preflight

`checkSessionStatus` consumes identity previously returned by `verifyIdentity`,
a trusted repository, and a trusted clock. The repository must perform a fresh,
consistent lookup and return exactly `subject`, `sessionId`, `accountStatus`,
`sessionStatus`, and `expiresAtMs`. Both statuses must explicitly be `active`,
the UUIDs must match the supplied identity, and the bounded integer expiration
must be strictly later than the clock sampled after the lookup completes. Missing,
revoked, disabled, malformed or unavailable facts all produce one generic denial.
The required expiry and status representation is a proposed local contract, not
proof of a particular provider's session model.

The returned immutable `session_status_checked` value records only this
preflight. The `VerifiedIdentity` TypeScript interface is structural: passing an
arbitrary object does not verify a JWT. Only a trusted caller may pass the output
of `verifyIdentity`; no endpoint or repository adapter is supplied here. The
lookup contract requires fresh, consistent data; this policy cannot establish
those properties or impose a timeout on an arbitrary repository implementation.

The verified-identity value does not retain JWT expiry, so a token may expire
while a lookup is pending. At the actual protected operation, the eventual
integration must revalidate token freshness and atomically recheck live
session/account state together with account generation, object ownership and
purpose-specific consent. This preflight never authorizes an operation and does
not replace the required database-side check.

```sh
deno test --cached-only --frozen --no-prompt supabase/functions/_shared/session_status_test.ts
```

# Request authentication preflight

`authenticateRequest` uses one bounded Bearer JWT from `Request.headers`.
It verifies the existing signed identity profile and reads current session
facts through the trusted repository. It checks the signed expiry at the same
post-lookup instant as the live session expiry and denies a clock regression.
The repository receives only subject and session IDs. Failure produces one
generic error without request data, repository errors or a cause. The request
body stays available for its endpoint reader.

This preflight provides point-in-time evidence. The actual protected operation
requires its own current-session, account-generation, ownership, consent and
transaction checks. Provider token compatibility and a live session repository
still need integration. [Bearer header](https://www.rfc-editor.org/rfc/rfc6750#section-2.1)

```sh
deno test --cached-only --frozen --no-prompt supabase/functions/_shared/authenticate_request_test.ts
```
