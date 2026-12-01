# P1-02 fast-end command contract

Implement a small Foundation-only, immutable, typed representation for the
proposed Contracts/v1 fast.end envelope and its revision/after-command
preconditions. Follow the exact accepted fixture profile, strict identifiers,
timestamps, wire names, allowed end reasons and rejection behavior. Account
generation is a distinct identifier, not a workspace ID. Do not invent support
for other payloads or claim authorization, persistence, retry hashing,
idempotency, sync or clinical validation. Avoid changes to shared contracts.

Test independent contract fixtures, round trips and meaningful rejection cases,
including unknown keys, malformed IDs/timestamps, revision values, unsupported
reasons and missing or mismatched fixed fields. Separate review and test must
verify cross-runtime fixture parity and Swift 6 isolation before the next task.
