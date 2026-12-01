# P1-04 local migration application: independent test

**Verdict: GREEN for the reviewed local synthetic migration component.** Testing used a separately frozen copy of the backend and the reviewer's corrected source hashes below. The retained task database had already been migrated and repaired by the implementer; it was not reset or repaired by this tester. The independent first application and repair scenarios ran against a new disposable PostgreSQL cluster inside a separately created test container.

## Results

- The frozen backend offline suite passed 28/28 (`python3 -m unittest discover -s tests`). These tests include mocked runner checks; their printed “applied” message is not a database operation.
- In an independent fresh PostgreSQL cluster, an injected migration failure left no private owner, private schemas or ledger. A conflicting preexisting private schema was refused and rolled back. The first application returned `applied`, and an exact repeat returned `unchanged`.
- Checksum and extra-ledger-row conflicts, third-party and PUBLIC schema/type/default-function grants, and unrelated role table and column grants were refused; after each transaction rolled back, the ledger remained intact and repeat returned `unchanged`.
- The `anon`, `authenticated` and unrelated NOLOGIN role had no effective usage on the ledger row type or its array. A transactional row-type grant showed the array's effective privileges follow its element type. PostgreSQL rejected direct array-type GRANT. Separately, synthetic catalog ACL tampering for both PUBLIC and the unrelated role on the generated array type was detected and rolled back. Catalog mutation was confined to this disposable cluster.
- A second database session holding the migration's advisory transaction lock caused a concurrent attempt with a short lock timeout to wait and fail safely; after release, repeat remained unchanged.
- A synthetic pre-repair state reproduced effective PUBLIC access on both types. An injected failure after the correction left that state unchanged; the exact precondition and revoke, followed by the full audit in one transaction, corrected it. A repeated repair was refused with no further change. These operations were confined to the disposable cluster.
- The guarded existing synthetic task database reported `unchanged` before and after stopping and restarting its database and engine. Its real transactional runner passed first-apply fixture, injected-failure rollback and 27 conflict cases; exact repeat remained unchanged.
- The independent container had no network, published ports, bind mounts or volumes, was identified by a unique name and nonce label, and was removed only after identity verification. The task engine and DB were stopped after the test. A final guard check showed VM stopped, task container and task network absent, and the synthetic volume retained; host tunnel port 55422 was not listening.

## Reproduction and evidence

The frozen backend was copied to `/tmp/p1-migration-independent.LjQhvN/backend` (excluding generated runtime directories) before execution. From that directory:

```sh
python3 -m unittest discover -s tests
scripts/local-db.sh start-engine
scripts/local-db.sh start
python3 scripts/apply-local-migrations.py
python3 scripts/test-local-migration-application.py
scripts/local-db.sh stop
scripts/local-db.sh stop-engine
scripts/local-db.sh start-engine
scripts/local-db.sh start
python3 scripts/apply-local-migrations.py
python3 scripts/test-local-migration-application.py
scripts/local-db.sh stop
scripts/local-db.sh stop-engine
```

The independent container harness is [IndependentMigrationApplication.py](independent-test/IndependentMigrationApplication.py); run it only against the guard-verified task engine and a frozen backend snapshot using `python3 IndependentMigrationApplication.py <snapshot-parent>`, where `<snapshot-parent>/backend` contains that snapshot. Its separate run returned exit code 0; [its output](independent-test/independent-live-verified.log) and [offline test output](independent-test/offline-tests.log) are retained. The guarded start/stop lifecycle was repeated around the harness, and only its uniquely labeled container was removed.

## Frozen source SHA-256

| File under `backend/` | SHA-256 |
| --- | --- |
| `scripts/apply-local-migrations.py` | `ab92fd49eb5e09df250f0183fb1498b64d046ed3575c57d10d373cba8b65ea7a` |
| `scripts/test-local-migration-application.py` | `bf1902346cce32d6f089990212bfba8840d37c0f9d94f0471e3fb56e76b3cb61` |
| `scripts/repair-local-ledger-type-acl.py` | `5f3995436f3d149195a84d378fb35b0c11b4b3b8b75d6a39989db2064486a33a` |
| `tests/test_ledger_acl_repair_runner.py` | `d75e0b4a6b63aa4399cc0951ec41879f580782cdd54135687f52800cb411d798` |
| `tests/test_migration_application_runner.py` | `dd8b17cdb062856071c56eeb5f57e1a6365fd2811c915f671818818017173c27` |
| `scripts/local_backend.py` | `52e776240a5ad6ef0f94cc4b0bbcfa1e60d04dfc1052f32e8c9c7f7f42696ecf` |
| `supabase/migrations/20261130000000_private_schema_foundation.sql` | `4b3aeaa890dbbd9447c724e54d6082cb4e7f980a9428372ad00a51db0d0dcbcd` |
| `evidence/local-ledger-type-acl-repair.md` | `0c6e6256ba449806dd84fac961ac2545921d2a9fcf65486da6580c4aa1a4cb44` |
| `README.md` | `554f330d08c72e4e2e49d0f64e40257e148a43b48488e1c6f6d6b75ddfde71e4` |

These checks establish behavior only for this synthetic local foundation and the tested frozen revision. They do not establish production migration safety, application table RLS, gateway authorization, guest network isolation or readiness for user data. No production service or credentials were used.
