# P1-02 local command metadata

Immutable Foundation-only command metadata carries typed local workspace,
command and device IDs, an instant and one of the six documented delivery
scopes. Local-only commands are classified as prohibited from cloud delivery;
other scopes still require authorization and purpose checks. A guest does not
need an account generation.

Independent [review](../../evidence/P1-02-local-command-metadata/independent-review.md)
and [tests](../../evidence/P1-02-local-command-metadata/independent-test.md)
passed, including scope, nominal identity, immutability and Sendable checks.
The component does not implement protected persistence, transport enforcement,
consent or synchronization.
