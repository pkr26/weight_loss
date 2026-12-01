# P1-04 private schema foundation

The first SQL migration defines private health and control schemas owned by a
non-login role and revokes default access for public, anon and authenticated
roles. Future migrations must create private objects using that owner or
independently establish equivalent tested defaults.

Independent [security review](../../evidence/P1-04-private-schema-foundation/independent-review.md)
and [testing](../../evidence/P1-04-private-schema-foundation/independent-test.md)
passed for the bounded rollback-only synthetic database tests. Both application
roles were denied direct schema, table, sequence and function operations;
collisions and injected failures rolled back. The task VM and database were
stopped after testing.

The migration has not yet been durably applied through a migration ledger.
Object-level RLS, authenticated gateway, live session/consent checks and guest
network isolation remain unverified.
