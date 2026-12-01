# P1-04 local backend bootstrap: independent security review

**Current result: GREEN for the bounded corrected revision below.** Earlier changes-requested findings and hashes are retained for history. This is a source-only review; no container, network, VM or database operation was run by the reviewer.

The wrapper checks the task directory's owner and permissions and the Docker engine's reported name and version. These checks do not establish that this task created or owns a pre-existing `wlp1` profile, engine or named volumes. A pre-existing user engine with the same name and no containers can satisfy the current guards, after which `start` can create resources or reuse a colliding volume on that engine. The README tells the operator not to reuse an existing profile, but standalone script invocations do not enforce that instruction. Bind a task-owned creation marker to a uniquely identified engine/profile and refuse unrecognized existing volumes or resources; verify the intended owned synthetic resources on subsequent operations. Add negative tests covering a same-named foreign engine and a colliding volume.

The config disables the API, authentication, migrations, seed and other services; the wrapper uses an explicit local Docker socket, pinned config/binaries, a clean subprocess environment and a temporary loopback tunnel. These source observations do not prove network isolation, safe cleanup or successful startup. The independent tester should distinguish the registry digest from Docker's image config ID and the running container's image ID, and inspect actual guest/host port exposure. No gateway, row-level authorization or production security is established by this component.

| File | Reviewed SHA-256 |
| --- | --- |
| `backend/scripts/local-db.sh` | `e53e6c7537988abcaed8f97af1a4d2456bd3c1375aca2873a9c0e7a148d3f242` |
| `backend/scripts/install-local-tools.py` | `b98838ae4f7416cea73bfea0d6cf63a197a08c23fe0815d9774bae9c28b7b294` |
| `backend/supabase/config.toml` | `2df1023918811e124bcd902e596723055d31fe6960dfd3ec033b7b499271bd42` |
| `backend/supabase/seed.sql` | `f7126313a9aa453fb81ab1508c8471949b41fb0310708b6d39f215beb0639242` |
| `backend/.gitignore` | `91d82e2517c46cd1eaf49cb625c49a5643e0b39d1fd97dbdfec37acf8a62baa4` |
| `backend/tests/test_local_db_guards.py` | `d2792a795d1bd53af00fdc98a428f73524acc8e6844be6df63b237a09e95b485` |
| `backend/README.md` | `fba814d3c6b145f3eea2daac92b3f677fb755e25c0aa247458ffa19a796bbc5a` |

## Ownership revision review

**Result: CHANGES REQUESTED for credential isolation.** The revised wrapper addresses the earlier accidental-collision concern with a fresh task-directory claim, a recorded VM and engine identity, serialized operations, checks of recorded containers, volume metadata and networks, and fail-closed handling of unrecognized or partially created resources. Recreating the built-in bridge on restart is accepted only after checking the recorded VM/engine, volume, remaining network IDs, bridge configuration and empty endpoints. These mechanisms are documented as guards against accidental collisions, not a hostile same-user boundary.

The revised `Guard` still supplies the user's actual `HOME` to every subprocess, including Supabase CLI. Isolating XDG and Docker configuration and rejecting linked project metadata does not establish that home-based CLI credentials or configuration cannot be discovered. The task requires synthetic local operation without production credentials. Give Supabase and Docker a task-owned private home, retaining the user's home only for tools that actually require it, and independently verify the isolation and local lifecycle. This reviewer did not execute any command against the VM or database.

| File | Revised reviewed SHA-256 |
| --- | --- |
| `backend/scripts/local_backend.py` | `1dc303cddec8686e54d0cb0fede57f8bc029c164c960eb0caa23b98aa7615894` |
| `backend/scripts/local-db.sh` | `37221aa00c9d5b26fcb77030e344e7e17b8327e36b42822969b0e5699216765e` |
| `backend/scripts/install-local-tools.py` | `b98838ae4f7416cea73bfea0d6cf63a197a08c23fe0815d9774bae9c28b7b294` |
| `backend/supabase/config.toml` | `2df1023918811e124bcd902e596723055d31fe6960dfd3ec033b7b499271bd42` |
| `backend/tests/test_local_db_guards.py` | `b7f1ea1a31e1b179c049ca4c2acdc8c6d8ff61a5cff4377e2c9ce429b8ed4b93` |
| `backend/README.md` | `e9482f6324b5344fc1da55c1fd991947a260442583e4a13c4ed79ea3c32f8d95` |

## Private-home re-review

The revised wrapper supplies an owned, non-symlink 0700 task home to Supabase, Docker, Lima and the SSH tunnel; it retains the user's home for Colima profile discovery. It supplies a restricted explicit environment to those processes and rejects an unsafe task home. The unit test source exercises the environment selection, absence of inherited access-token and Docker-context variables, and symlink rejection. The prior fresh-engine, marker, volume, container, bridge, lock and partial-failure guards remain. This is accidental-resource isolation, not a defense against a hostile process running as the same user.

The independent tester must reproduce the lifecycle and adversarial guards on this exact revision, inspect the actual process environment and local network exposure without disclosing credentials, and verify cleanup. The guest database port is documented as exposed on guest interfaces; this review does not establish network isolation, credential access behavior outside the inspected environment, gateway authentication, row-level security, migrations or production readiness.

| File | Corrected reviewed SHA-256 |
| --- | --- |
| `backend/scripts/local_backend.py` | `52e776240a5ad6ef0f94cc4b0bbcfa1e60d04dfc1052f32e8c9c7f7f42696ecf` |
| `backend/scripts/local-db.sh` | `37221aa00c9d5b26fcb77030e344e7e17b8327e36b42822969b0e5699216765e` |
| `backend/scripts/install-local-tools.py` | `b98838ae4f7416cea73bfea0d6cf63a197a08c23fe0815d9774bae9c28b7b294` |
| `backend/supabase/config.toml` | `2df1023918811e124bcd902e596723055d31fe6960dfd3ec033b7b499271bd42` |
| `backend/supabase/seed.sql` | `f7126313a9aa453fb81ab1508c8471949b41fb0310708b6d39f215beb0639242` |
| `backend/.gitignore` | `91d82e2517c46cd1eaf49cb625c49a5643e0b39d1fd97dbdfec37acf8a62baa4` |
| `backend/tests/test_local_db_guards.py` | `f973a1bac89a4d5d08f4a5bd4f4c20524fc84ee83e71093a179b299629e36a8c` |
| `backend/README.md` | `c9cfdabb22df7b47c0d1e01d02908c20c5cf16295f419848ab56801a31c62efb` |
