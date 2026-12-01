# P1-02 fast-end contract

ProductCore now supplies an immutable typed representation of the proposed
`fast.end` command and both preconditions, including a distinct account
generation identifier. The strict decoder rejects ambiguous duplicate keys,
invalid wire values and unsafe diagnostic output. The proposed fixture profile
is now 0.3.0 and its Python raw-ingress harness enforces the documented rules.

Independent [review](../../evidence/P1-02-fast-end-contract/independent-review.md)
and [testing](../../evidence/P1-02-fast-end-contract/independent-test.md) passed
for the bounded contract: 183 cross-runtime raw inputs, Swift and Python tests,
and a clean simulator package build. No running gateway, authorization,
persistence, idempotency or synchronization was verified. Profile narrowing
requires future consumers to enforce the same raw-wire rules; previous mutation
evidence for changed inputs must be refreshed.
