# P1-04 request authentication preflight

The shared request reader accepts a bounded Bearer JWT, verifies the
signature and claims, and checks current account and session facts. The
same post-lookup clock sample governs both expiration checks. The session
reader sees only the verified subject and session IDs. Errors are generic
and endpoint code receives the original unread body.
[Request preflight](../../backend/supabase/functions/_shared/authenticate_request.ts)
· [Bearer header](https://www.rfc-editor.org/rfc/rfc6750#section-2.1)

Separate security review and testing approved
`73c77245f4469f52a9aa5f12f8a31a1edb52e2e3`. The pinned offline Deno
invocation passed all 29 cases and four independently authored probes
passed. Fifteen Python entrypoint checks passed. The tester detected both
an exact-expiry regression and omission of the selected test suite.
[Implementation checks](../../evidence/P1-04-request-authentication-preflight/implementation-checks.json)
· [Code review](../../evidence/P1-04-request-authentication-preflight/independent-review.json)
· [Independent test](../../evidence/P1-04-request-authentication-preflight/independent-test.json)

The full foundation invocation stopped in ProductData while the Mac was
screen-locked. A direct temporary-file probe confirmed that writes with
complete protection were denied. The preceding revision independently
reproduced the same stop. A fresh full run is due on an unlocked host.
[Host evidence](../../evidence/P1-04-request-authentication-preflight/locked-host.json)

Provider compatibility, the live session source, and authorization in the
actual protected operation remain open. There is no schema migration.
