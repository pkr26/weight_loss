# Independent test: P1-04 local backend bootstrap

**Result: GREEN for the tested task-owned engine restart, synthetic database lifecycle and isolation guards; first-time provisioning remains outside this independent run.**  
Date: 2026-11-30. Tester: independent agent `/root/tester`.

A fresh backend copy excluded generated Supabase state and Python caches. All
11 frozen source files matched the workspace after testing, including the
corrected revision reviewed independently for security. SHA-256:

```text
91d82e2517c46cd1eaf49cb625c49a5643e0b39d1fd97dbdfec37acf8a62baa4  backend/.gitignore
c9cfdabb22df7b47c0d1e01d02908c20c5cf16295f419848ab56801a31c62efb  backend/README.md
b98838ae4f7416cea73bfea0d6cf63a197a08c23fe0815d9774bae9c28b7b294  backend/scripts/install-local-tools.py
37221aa00c9d5b26fcb77030e344e7e17b8327e36b42822969b0e5699216765e  backend/scripts/local-db.sh
52e776240a5ad6ef0f94cc4b0bbcfa1e60d04dfc1052f32e8c9c7f7f42696ecf  backend/scripts/local_backend.py
2df1023918811e124bcd902e596723055d31fe6960dfd3ec033b7b499271bd42  backend/supabase/config.toml
1b2042e9f2481dd5a327aef46869be5d3edd4e63b614b62f69e9e7365e98b1e4  backend/supabase/functions/_shared/README.md
7126edf1c495ff8becb23950806151808fab1cc4730048f6cbcb33e7a8a613f0  backend/supabase/functions/_shared/raw_json.ts
cf7162b7aee4cda390e958067a1ca099f3d81bd5151d36a01013c085caee6b9f  backend/supabase/functions/_shared/raw_json_test.ts
f7126313a9aa453fb81ab1508c8471949b41fb0310708b6d39f215beb0639242  backend/supabase/seed.sql
f973a1bac89a4d5d08f4a5bd4f4c20524fc84ee83e71093a179b299629e36a8c  backend/tests/test_local_db_guards.py
```

Environment: macOS arm64, Colima 0.10.3, Lima 2.2.0, Docker CLI/Engine 29.5.2,
Supabase CLI 2.118.0, Python 3.9.6. Only the previously created, marker-verified
task profile `wlp1final`, task state `/tmp/wlp1final` and its task socket were
used. The profile was stopped and its recorded container absent before the test.
No other project, Docker context or profile was selected.

Commands (`$workdir` is a fresh temporary directory):

```sh
rsync -a --exclude '.temp' --exclude '.branches' --exclude '__pycache__' backend/ "$workdir/backend/"
cd "$workdir/backend"
python3 -m unittest discover -s tests -p test_local_db_guards.py
python3 "$workdir/IndependentBootstrapGuardTests.py" "$workdir/backend/scripts/local_backend.py"
scripts/local-db.sh start-engine
# Inspect only filtered task-engine metadata; do not dump container environment.
python3 "$workdir/monitored-start.py"
scripts/local-db.sh status
scripts/local-db.sh smoke
python3 "$workdir/live-adversarial.py"
scripts/local-db.sh stop
scripts/local-db.sh stop-engine
scripts/local-db.sh start-engine
scripts/local-db.sh start
scripts/local-db.sh smoke
scripts/local-db.sh stop
scripts/local-db.sh stop-engine
scripts/local-db.sh status  # Expected refusal: task VM is not running.
```

Results:

- The authored offline guard suite passed 15/15; a separate independent suite
  passed 5/5. Tests used fake runners and temporary directories to exercise
  same-named foreign engine identity, foreign volume/network metadata,
  changed bridge shape/endpoints, safe restart, lock/ownership behavior and
  exclusion of inherited remote context/token variables. Docker, Supabase and
  Lima child environments are directed to the private task home in the tested
  seam; Colima retains the actual home to locate its task profile.
- The actual recorded engine started, the synthetic Postgres container became
  healthy, and `smoke` returned the expected constant query and PostgreSQL 17.6
  version. The database stopped, retained its recorded synthetic volume, and
  the task engine stopped. A second engine restart, database start, smoke,
  database stop and engine stop all passed. Docker recreated its bridge ID;
  the guard accepted it only after the recorded engine, volume and bridge shape
  checks. The final task VM is stopped, its marker records no active database
  container or project network, and no host listener remains on TCP 55422.
- In the verified task engine, an independently created, uniquely labeled extra
  volume caused `status` to refuse an unexpected volume. Only that test-created
  volume was removed afterward; the recorded synthetic database volume remained
  intact and matched its marker. Same-named foreign volume/engine cases were
  exercised with the fake-runner tests, not by deleting the existing volume.
- Independently filtered inspection showed the local image config ID, pinned
  registry RepoDigest and running container image ID each equal
  `sha256:658d1c9b09ae4f61b8e95087b6859181b4b7d6940d769cf7b605609c8aad43e9`.
  RepoDigest and image config ID are different OCI identity concepts despite
  the observed equal values here; no whole-image provenance/SBOM audit follows.
- Actual Docker port inspection reported guest bindings `0.0.0.0:55422` and
  `[::]:55422` for container TCP 5432. The startup SSH forward was bound only
  to host loopback and closed afterward; no host TCP 55422 listener remained.
  The VM config reported no host mounts, SSH-agent forwarding or automatic
  host TCP forwarding; guest `findmnt` showed no virtiofs/9p/sshfs mounts.
  **All-interface guest exposure remains a network-isolation limitation.**
- Filtered `ps` observations during startup saw the Supabase and Docker child
  processes with private task HOME and Docker configuration, explicit task
  socket, and no inherited `SUPABASE_ACCESS_TOKEN` or `DOCKER_CONTEXT`. The
  Apple `/usr/bin/ssh` process environment was not visible via `ps` on this
  host (a controlled `/bin/sleep` environment was likewise hidden), so the
  SSH environment claim rests on reviewed source and fake-runner behavior,
  not direct process-environment observation. No raw environment, CLI keys,
  database secrets or user data were recorded.
- A narrow scan of the frozen backend found no PEM private-key block or JWT-like
  token. This is not a complete secret scan. Scripts, sanitized test logs and
  monitoring methodology are retained in `independent-test/`.

Limitations: The live run restarted an already created, explicitly task-owned
VM and used its already loaded pinned image and retained synthetic volume. It
**did not independently rerun first-time engine creation, downloads or registry
pull**; the implementer's separate evidence covers those steps. It did not prove
guest/physical network isolation, RLS, migrations, authentication, a running
gateway, streaming limits, production security or full P1 acceptance.
