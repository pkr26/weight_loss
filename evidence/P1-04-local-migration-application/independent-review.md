# P1-04 local migration application: independent security review

**Current result: GREEN for the bounded corrected revision below.** Earlier findings and hashes remain for history. This review inspected source only; the reviewer did not execute SQL, containers, network operations or tests.

The repeat audit rejects PUBLIC and grants effective for `anon` and `authenticated`, but does not reject grants to an unrelated third role. For example, an unrelated role may receive schema `USAGE`, ledger `SELECT`, or a default function `EXECUTE` grant without being a member of either application role, and the inspected audit does not flag that grant. This is inconsistent with the documented private/default-deny and unexpected-state refusal behavior. Define and enforce an explicit approved-grantee allowlist for private schema, ledger table/column and owner default ACLs, and exercise unrelated-role grants in rollback-only conflict tests.

The inspected revision otherwise uses a task-guarded target, checks the exact migration bytes, serializes with both the task lock and a transaction advisory lock, and applies schema creation and the ledger row in one transaction. Its repeat checks include schema/owner membership, inventory, column-level grants and table inheritance. These are source observations, not independent proof of runtime behavior.

The component is limited to synthetic local database migration. It does not establish table-level RLS, authenticated gateway access, guest network isolation or production readiness. The independent tester must reproduce initial application, repeat, conflicts, rollback, concurrency and restart on the corrected revision.

| File | Reviewed SHA-256 |
| --- | --- |
| `backend/scripts/apply-local-migrations.py` | `82f6da10e924f179bcb11c2b5fb32fc2b8ae551ba8463abf647283bbbac07c2b` |
| `backend/scripts/test-local-migration-application.py` | `2aaf712a3c1354b092fbdc95aff1d95d2f4f9ea35bcad763769aebd390f93976` |
| `backend/tests/test_migration_application_runner.py` | `dd8b17cdb062856071c56eeb5f57e1a6365fd2811c915f671818818017173c27` |
| `backend/scripts/local_backend.py` | `52e776240a5ad6ef0f94cc4b0bbcfa1e60d04dfc1052f32e8c9c7f7f42696ecf` |
| `backend/supabase/migrations/20261130000000_private_schema_foundation.sql` | `4b3aeaa890dbbd9447c724e54d6082cb4e7f980a9428372ad00a51db0d0dcbcd` |
| `backend/README.md` | `7241da87c854d21db7cc5da31a130eaeb8b72238db60ed302bdbe67a0a8afb5d` |

## Grantee allowlist revision

**Result: CHANGES REQUESTED for an additional type-ACL gap.** The revised source enforces owner-only grantees on the private schemas, ledger table/columns and owner global/schema default ACLs, addressing the initial finding. It also retains the direct and inherited application-role checks. The ledger's generated composite row type and array type have separate `pg_type` ACLs; those admitted type ACLs are not checked. An unrelated role or PUBLIC can be granted type usage without changing the currently inspected schema/table/column/default ACLs. Schema denial still blocks use by itself, but the repeat audit would accept modified private type-ACL state despite its documented fail-closed claim. Audit the admitted type ACLs or explicitly narrow the contract with a reviewed security rationale, and add rollback-only tests.

| File | Re-reviewed SHA-256 |
| --- | --- |
| `backend/scripts/apply-local-migrations.py` | `17dc07a2d8970c3c2b228e4965173ff74a7f97c9e8b77edd20457caa93d5361d` |
| `backend/scripts/test-local-migration-application.py` | `cd2197e0844d596ba2d508468343869e990c282ee4b91590d95a9fee285d8d8d` |
| `backend/tests/test_migration_application_runner.py` | `dd8b17cdb062856071c56eeb5f57e1a6365fd2811c915f671818818017173c27` |
| `backend/README.md` | `5f9e2bbde6cc54adf2074fbb1aed2a859444c66d15f5ed82551d47346aa71e43` |

## Ledger row-type ACL correction

The corrected first-apply transaction explicitly revokes PUBLIC and application-role access on the ledger composite row type. Its repeat audit checks row/array type identity, owner-only explicit grants and effective application-role USAGE, alongside the previously reviewed schema, table, column, owner and default-ACL checks. The array's effective privileges are inherited from its element type. The conflict test source includes unrelated-role and PUBLIC row-type grants and the delegated array behavior.

The one-time local synthetic correction verifies task resources and the known pre-correction row/array ACL state under the task lock and transaction advisory lock. It performs the revoke and the pinned full migration audit in the same database transaction before commit. Thus an unexpected audited state causes rollback rather than a committed partial repair. The correction is narrowly scoped to the local synthetic ledger; it is not a production migration. The source of its runner tests checks the guarded target, transaction ordering and failure reporting.

The independent tester must reproduce the exact corrected revision's first application, repeat, conflict rejection, injected failure rollback and restart persistence, and verify the one-time correction's precondition and rollback using only task-owned synthetic resources. This review did not execute those operations. Gateway authorization, actual application tables/RLS, guest network isolation and production readiness remain unverified.

| File | Corrected reviewed SHA-256 |
| --- | --- |
| `backend/scripts/apply-local-migrations.py` | `ab92fd49eb5e09df250f0183fb1498b64d046ed3575c57d10d373cba8b65ea7a` |
| `backend/scripts/test-local-migration-application.py` | `bf1902346cce32d6f089990212bfba8840d37c0f9d94f0471e3fb56e76b3cb61` |
| `backend/scripts/repair-local-ledger-type-acl.py` | `5f3995436f3d149195a84d378fb35b0c11b4b3b8b75d6a39989db2064486a33a` |
| `backend/tests/test_ledger_acl_repair_runner.py` | `d75e0b4a6b63aa4399cc0951ec41879f580782cdd54135687f52800cb411d798` |
| `backend/tests/test_migration_application_runner.py` | `dd8b17cdb062856071c56eeb5f57e1a6365fd2811c915f671818818017173c27` |
| `backend/scripts/local_backend.py` | `52e776240a5ad6ef0f94cc4b0bbcfa1e60d04dfc1052f32e8c9c7f7f42696ecf` |
| `backend/supabase/migrations/20261130000000_private_schema_foundation.sql` | `4b3aeaa890dbbd9447c724e54d6082cb4e7f980a9428372ad00a51db0d0dcbcd` |
| `backend/evidence/local-ledger-type-acl-repair.md` | `0c6e6256ba449806dd84fac961ac2545921d2a9fcf65486da6580c4aa1a4cb44` |
| `backend/README.md` | `554f330d08c72e4e2e49d0f64e40257e148a43b48488e1c6f6d6b75ddfde71e4` |
