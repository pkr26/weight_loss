# P1-04 backend raw JSON boundary

The server-only Deno parser rejects malformed or ambiguous raw JSON, invalid
Unicode and nonfinite numeric values within explicitly documented input and
depth limits. It retains numeric lexemes exactly for downstream schema
validation. The shared Python fixture ingress and proposed v0.3.0 profile also
reject unpaired surrogates and enforce the 1,024-digit integer-token ceiling.

Independent [security review](../../evidence/P1-04-backend-raw-json/independent-review.md)
and [testing](../../evidence/P1-04-backend-raw-json/independent-test.md) passed
for this offline component, including 191 cross-runtime cases and refreshed Swift
fast-end tests. No gateway, streaming request limit, authentication, database
authorization or deployed service was verified. Actual Python 3.11+ configured
low integer-limit execution remains unverified; the tester simulated that bound.
