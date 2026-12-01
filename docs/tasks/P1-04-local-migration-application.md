# P1-04 local migration application

Build a guarded, repeatable way to apply the reviewed private-schema migration
to the task-owned synthetic local database, with durable migration history and
checksum validation. Scope explicitly to the verified isolated engine and
local Postgres; never use linked projects, arbitrary database targets, network
credentials or destructive reset. An exact repeat should be a safe no-op;
conflicting or partial state must fail closed. Protect concurrent runs and keep
schema creation and ledger entry atomic.

Use the real synthetic database to test initial application, exact repeat,
changed checksum or conflicting state, failure rollback, and restart persistence.
An independent security reviewer and separate tester must verify before the next
component. No object-level RLS, gateway, real accounts, remote deployment or
production security claim follows.
