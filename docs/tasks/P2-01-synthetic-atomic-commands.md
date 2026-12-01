# P2-01 synthetic atomic command transaction

Implement a small SwiftData-backed **synthetic-only** transaction fixture for
the local command/receipt/outbox invariant in docs/data-and-sync.md. Commit one
synthetic record mutation and its command receipt atomically; a localOnly
command never creates a cloud outbox entry. For test-only eligible cloud scopes,
the synthetic outbox entry must be committed in the same transaction; no real
consent, delivery, transport, authorization or user-health storage is implied.
Use isolated test-owned stores and Swift 6 isolation. Detect duplicate command
IDs and distinguish identical replay from conflicting reuse without leaking
payloads. Do not alter the previously reviewed synthetic protection schema or
wire this fixture to the app.

Test actual SwiftData persistence/reopen and concurrent commands, injected
failures before each stage and save/rollback, duplicate replay versus conflict,
localOnly no-outbox behavior, and immutability/ID handling. A separate security
reviewer and tester must approve before the next component. Physical iPhone
protection, real-data migration/recovery and actual sync remain open.
