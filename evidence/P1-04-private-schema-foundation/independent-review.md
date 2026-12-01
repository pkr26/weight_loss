# P1-04 private schema foundation: independent security review

**Result: GREEN for the bounded source revision below.** This reviewer inspected source only and did not run SQL, the database, VM, network or tests.

The migration creates a dedicated non-login, non-superuser, non-bypass-RLS owner and the `health` and `control` schemas without silently adopting existing names. It revokes schema access from PUBLIC, `anon` and `authenticated`. It acts as the actual creating owner when revoking global default grants, including PUBLIC function execution and type usage. The privileged migration creator is granted explicit SET capability without inheritance; that creator remains a sensitive privileged principal. Future objects must be created as this owner or have their actual creator's defaults separately configured and tested.

The synthetic SQL tests inspect effective schema, table, sequence, function and type privileges, check owner membership and run actual denied operations as both application roles. The pinned runner verifies the task-local engine/container/volume through the existing guard, uses a fixed container ID and SQL inputs, runs collision, migration, tests and repeat checks inside a transaction, and checks that the role and schemas are absent afterward. Offline runner tests cover refusal before execution and failed/unverified rollback paths.

The separate tester must execute this exact revision against the isolated synthetic database, including failure and cleanup checks. The SQL runner rolls its migration back; it does not install a persistent schema. These checks do not prove table-level RLS policies, JWT/session checks, gateway bypass prevention, cloud authorization or production readiness. Guest-network isolation remains unverified.

| File | Reviewed SHA-256 |
| --- | --- |
| `backend/supabase/migrations/20261130000000_private_schema_foundation.sql` | `4b3aeaa890dbbd9447c724e54d6082cb4e7f980a9428372ad00a51db0d0dcbcd` |
| `backend/supabase/tests/private_schema_foundation.sql` | `c33e49b3f4ff7d21cc75dd5e59c340a94397a6db42a812222e5fe600361ac0d8` |
| `backend/scripts/test-private-schema.py` | `9b5caa56292f32a0c84afafd804158ffbb137231165b32397a94320669abaccd` |
| `backend/tests/test_private_schema_runner.py` | `9c260d4bb8b56a21b6d2fb310189f4a22c716a243b0adfa28056f07a99b727b4` |
| `backend/scripts/local_backend.py` | `52e776240a5ad6ef0f94cc4b0bbcfa1e60d04dfc1052f32e8c9c7f7f42696ecf` |
| `backend/README.md` | `ebf12e858593f9c24a906fefeb139f5889384d1ccaf9b42a6b937839ce890aad` |
