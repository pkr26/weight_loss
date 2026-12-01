# Synthetic local ledger type ACL correction

On the task-owned local database, the ledger table created by the earlier
local migration runner had a row type with `typacl IS NULL`; PostgreSQL
therefore reported `USAGE` for `anon` on both the row type and its array type.
The private ledger schema itself denied `anon` access, so this did not make the
ledger directly accessible through that schema. PostgreSQL delegates array type
privileges to the element type and refuses direct array privilege changes.

The one-time `scripts/repair-local-ledger-type-acl.py` contains the exact
transaction and pins the updated migration audit. It checks the task engine,
container and volume, takes the migration advisory lock, requires the known
implicit row/array ACL state and then runs this correction as the owner:

```sql
REVOKE ALL ON TYPE weight_loss_migration_history.applied
  FROM PUBLIC, anon, authenticated;
```

The transaction runs the complete checksum, schema, owner, object and privilege
audit before committing. A deliberate unrelated schema grant caused the repair
to fail and roll back; the following unmodified run then confirmed the original
precondition and committed successfully. Afterward, both row and array effective
`anon`/`authenticated` USAGE are denied, and an exact application repeat returned
`unchanged`. No production database or user data was involved. The repair refuses
to repeat once the row type has an explicit ACL.

Newly created synthetic ledgers perform the same revoke in their initial atomic
transaction. `scripts/test-local-migration-application.py` exercises the
first-apply and failure-rollback paths with separate synthetic names and verifies
both row and array effective privileges; its names are substituted only inside
the transactional test and do not change the reviewed migration file.
