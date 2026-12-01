# P1-04 local migration application

The reviewed private-schema migration and a checksum ledger are durably applied
to the guarded synthetic local Postgres volume. An exact repeat is a safe no-op;
changed grants, schemas, ledger state or checksum are rejected. A one-time
transaction corrected the previously created synthetic ledger's generated row
type permissions.

Independent [security review](../../evidence/P1-04-local-migration-application/independent-review.md)
and [testing](../../evidence/P1-04-local-migration-application/independent-test.md)
passed for first apply, repeat, rollback, concurrency, permission drift and
restart persistence using task-owned synthetic resources. The VM was stopped.
Guest network isolation, real table RLS, authenticated gateway and production
migration safety remain unverified.
