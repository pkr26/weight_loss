# P1-04 backend raw JSON boundary

Implement a small, reusable Deno/TypeScript raw JSON parser under the backend
server-only shared directory. Enforce the proposed v0.3.0 raw-wire rules before
JSON objects lose duplicate members: reject duplicate decoded member names at
all nesting depths, non-JSON numeric constants and numbers that overflow to
non-finite values. Require valid UTF-8, a bounded body size and bounded nesting;
document concrete limits as provisional infrastructure limits rather than
changing an endpoint contract. Reject malformed input without exposing data in
errors. Preserve exact Unicode scalar identity and detect escaped-equivalent
names. No endpoint, authentication, deployment, persistence or production
security claim follows from this parser.

Use synthetic cross-runtime fixtures and independent negative testing, including
key ordering, nested arrays, Unicode/surrogates, malformed and oversized input,
nonfinite values and sensitive canaries. A separate security reviewer must review
final code before the independent tester and next component.
