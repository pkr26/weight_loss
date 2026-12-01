# Independent test: P1-04 private database schema foundation

**Result: GREEN for the tested synthetic transactional migration and access-denial checks.**  
Date: 2026-11-30. Tester: independent agent `/root/tester`.

A fresh backend snapshot excluded generated Supabase state and Python caches.
All 15 source files matched the workspace after testing, including the exact
migration, test runner and guard hashes in the separate security review. SHA-256:

```text
91d82e2517c46cd1eaf49cb625c49a5643e0b39d1fd97dbdfec37acf8a62baa4  backend/.gitignore
ebf12e858593f9c24a906fefeb139f5889384d1ccaf9b42a6b937839ce890aad  backend/README.md
b98838ae4f7416cea73bfea0d6cf63a197a08c23fe0815d9774bae9c28b7b294  backend/scripts/install-local-tools.py
37221aa00c9d5b26fcb77030e344e7e17b8327e36b42822969b0e5699216765e  backend/scripts/local-db.sh
52e776240a5ad6ef0f94cc4b0bbcfa1e60d04dfc1052f32e8c9c7f7f42696ecf  backend/scripts/local_backend.py
9b5caa56292f32a0c84afafd804158ffbb137231165b32397a94320669abaccd  backend/scripts/test-private-schema.py
2df1023918811e124bcd902e596723055d31fe6960dfd3ec033b7b499271bd42  backend/supabase/config.toml
1b2042e9f2481dd5a327aef46869be5d3edd4e63b614b62f69e9e7365e98b1e4  backend/supabase/functions/_shared/README.md
7126edf1c495ff8becb23950806151808fab1cc4730048f6cbcb33e7a8a613f0  backend/supabase/functions/_shared/raw_json.ts
cf7162b7aee4cda390e958067a1ca099f3d81bd5151d36a01013c085caee6b9f  backend/supabase/functions/_shared/raw_json_test.ts
4b3aeaa890dbbd9447c724e54d6082cb4e7f980a9428372ad00a51db0d0dcbcd  backend/supabase/migrations/20261130000000_private_schema_foundation.sql
f7126313a9aa453fb81ab1508c8471949b41fb0310708b6d39f215beb0639242  backend/supabase/seed.sql
c33e49b3f4ff7d21cc75dd5e59c340a94397a6db42a812222e5fe600361ac0d8  backend/supabase/tests/private_schema_foundation.sql
f973a1bac89a4d5d08f4a5bd4f4c20524fc84ee83e71093a179b299629e36a8c  backend/tests/test_local_db_guards.py
9c260d4bb8b56a21b6d2fb310189f4a22c716a243b0adfa28056f07a99b727b4  backend/tests/test_private_schema_runner.py
```

Environment: task-owned `wlp1final` Colima VM and pinned synthetic Supabase
Postgres image, with guarded Docker socket and task-local subprocess environment;
Python 3.9.6 on macOS arm64. No hosted project or real user records were used.

Commands (`$workdir` is a fresh temporary directory):

```sh
rsync -a --exclude '.temp' --exclude '.branches' --exclude '__pycache__' backend/ "$workdir/backend/"
cd "$workdir/backend"
python3 -m unittest discover -s tests -p test_local_db_guards.py
python3 -m unittest discover -s tests -p test_private_schema_runner.py
scripts/local-db.sh start-engine
scripts/local-db.sh start
python3 scripts/test-private-schema.py
# The independent script and its SQL fixture are saved under independent-test/.
# Adjust their root paths to $workdir before use; the script verifies the task
# guard and creates a unique, ownership-tagged disposable database.
python3 "$workdir/independent-postgres.py"
scripts/local-db.sh stop
scripts/local-db.sh stop-engine
```

Results:

- Offline guard unit tests passed 15/15; runner unit tests passed 5/5. These use
  test doubles and do not by themselves establish a live SQL result.
- The reviewed runner succeeded on the actual guarded synthetic Postgres
  container. It applied the pinned migration and authored checks within a
  rollback transaction, rejected schema collisions and repeat execution, and
  verified no private schemas or owner role remained afterward.
- Independently, a uniquely named database was created only after confirming
  the name and private role were absent, tagged with a synthetic ownership
  marker and verified before deletion. In a transaction the migration created
  the `health` and `control` schemas and the non-login, non-superuser,
  no-create-role/no-create-database/no-inherit/no-replication/no-bypass-RLS
  `weight_loss_private_owner`. The tester created synthetic tables, sequences,
  functions and types while acting as that actual owner.
- Effective privilege checks for `anon` and `authenticated` found no schema
  USAGE/CREATE, table SELECT/INSERT/UPDATE/DELETE/TRUNCATE/REFERENCES/TRIGGER,
  sequence USAGE/SELECT/UPDATE, function EXECUTE or type USAGE in either
  schema. An ACL check found no PUBLIC grant on either schema. Actual operations
  under each role were denied for table reads/inserts, sequence use, function
  calls and schema object creation in both schemas.
- Separate real transactions verified that an injected division-by-zero failure,
  pre-existing `health`, pre-existing `control`, pre-existing owner role, and
  a repeated migration fail and leave no schema/role residue. Collision
  fixtures existed only inside their own rolled-back synthetic transactions.
  The ownership-tagged test database was dropped and confirmed absent; the
  baseline `postgres` database had no private schema/owner residue afterward.
- The task database and engine were stopped afterward. The marker recorded no
  active container or project network, the synthetic volume was retained as
  designed, and no host listener remained on TCP 55422. Independent SQL,
  orchestration and sanitized results are saved under `independent-test/`.

Limitations: The migration was intentionally rolled back; no persistent
production migration is installed. Default privileges were verified for objects
created as `weight_loss_private_owner`; future object creators need their own
reviewed defaults. These tests do not establish real object-level RLS, live
JWT/session/consent enforcement, gateway authorization or bypass prevention,
physical/guest network isolation, production security, or full P1 acceptance.
