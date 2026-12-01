# P2-01 synthetic atomic commands

A DEBUG-only SwiftData fixture stages a synthetic record, command receipt and
eligible test outbox entry in one save. Local-only commands create no outbox
entry; identical replays and conflicting command reuse are distinguished.
[Independent security review](../../evidence/P2-01-synthetic-atomic-commands/independent-review.md)
and [testing](../../evidence/P2-01-synthetic-atomic-commands/independent-test.md)
passed, including SwiftData save failure, process termination and replay.

This is not a production health store, consent check, delivery or sync. A
SwiftData framework error logged a synthetic path; framework-log redaction,
real-data safety, disk-full/power-loss and the P2 gate remain open.
