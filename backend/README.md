# Backend services

This is the backend workspace. The current local bootstrap starts a synthetic
Postgres instance only; it does not implement a gateway, production accounts,
authorization, RLS, migrations or synchronization. The planned backend uses
Postgres and Deno Edge Functions.

- `supabase/migrations/` will hold ordered SQL migrations, constraints, and
  row-level authorization policies.
- `supabase/functions/service/` will hold the API and provider gateway.
- `supabase/functions/_shared/` will hold server-only validation and policy code.
- `supabase/tests/` will hold local integration, authorization, and contract tests.

Use an isolated local environment and synthetic data during development.
Authorization belongs at the gateway and database. Service credentials and
vendor keys stay on the backend. The [shared contracts](../Contracts/README.md)
stay at the repository root so the Swift client and backend can verify the same
wire shapes. See [data and synchronization](../docs/data-and-sync.md) and
[security and privacy](../docs/security-and-privacy.md).

## Task-isolated local database

This macOS arm64 bootstrap starts a synthetic Postgres instance only. It uses a
fresh Colima profile `wlp1final`, task state under `/tmp/wlp1final`, and pinned
tools under `/tmp/wlp1-toolchain`. It never selects the default Docker context or
a hosted Supabase project. Use synthetic data only; never reuse or publish
local development credentials.

1. From `backend/`, run `python3 scripts/install-local-tools.py`. It downloads
   and verifies Colima 0.10.3, Lima 2.2.0, Docker CLI 29.5.2 and Supabase CLI
   2.118.0, or verifies an existing matching toolchain. It refuses mismatches.
2. Place the VM image at `/tmp/wlp1-toolchain/colima-docker.raw.gz`, downloaded
   from `https://github.com/abiosoft/colima-core/releases/download/v0.10.4/ubuntu-24.04-minimal-cloudimg-arm64-docker.raw.gz`.
   The wrapper independently checks its SHA-512 before creating the VM:
   `32242674b046b5057e60c4aba334b51e3665f05412cda89ed081cc2de153ae5c41f6b105b5c442cbe48d78e2cc21e9ba1950e406b6fb4fc2fd1dd2259240abbd`.
3. Run `scripts/local-db.sh create-engine`, then `scripts/local-db.sh image`.
   Creation exclusively claims a fresh task directory and refuses an existing
   task profile. It records the new VM identity, Docker engine ID, and default
   networks only after verifying there are no containers, volumes or host mounts.
   The image command pins both the registry digest and the local image config ID;
   these are different kinds of OCI identifiers even though their observed values
   here happen to be equal. Both must independently match before database startup.
4. Run `scripts/local-db.sh start`, `status`, `smoke`, and `stop`. The wrapper
   serializes operations and checks recorded VM, engine, network, container, and
   volume identities. Docker, Supabase, Lima and the SSH tunnel receive a
   private, task-owned HOME; Colima retains the actual HOME to locate its profile.
   It records a newly created synthetic volume only after it
   was confirmed absent and startup succeeded. The volume is retained on stop
   and must still match its recorded metadata for a later restart.
5. Run `scripts/local-db.sh stop-engine` when finished. To use the previously
   recorded profile later, run `scripts/local-db.sh start-engine` and then
   `start`. Docker may recreate its built-in bridge at engine restart: the
   wrapper accepts its new ID only on the recorded engine, after verifying its
   recorded standard configuration, empty endpoints and all other resources.
   An unrecognized profile, engine, volume, changed marker, or partial
   startup is not adopted or deleted: stop and inspect it manually. In particular,
   a crash before a fresh VM or database volume is recorded requires manual
   inspection. The wrapper never automatically cleans up unrecognized resources.

The VM uses no host-directory mounts or automatic host TCP forwarding. The
Supabase container publishes PostgreSQL on all interfaces **inside the guest**;
that does not establish guest network isolation. During startup the wrapper opens
a temporary SSH tunnel bound to host loopback `127.0.0.1:55422` and closes it
afterward. The task marker and engine ID guard against accidental collisions;
they are not a security boundary against a hostile process running as the same
macOS user. Physical network isolation and production security remain unverified.

The fixed configuration disables the API, Auth, Storage, Realtime, Edge runtime,
Studio, analytics, app migrations and automatic seed. `seed.sql` and the smoke
query use constants; the bootstrap does not itself create health schemas. The CLI receives an explicit
local environment, never `--all` or `--no-backup`. Configuration changes require
updating its integrity pin and another review. Production configuration and future
database authorization require separate security evidence.

## Private schema foundation

The ordered migration `supabase/migrations/20261130000000_private_schema_foundation.sql`
creates private `health` and `control` schemas owned by a dedicated non-login,
non-superuser, non-bypass-RLS role. It refuses existing names. The migration
allows its privileged creator to assume that owner without inheriting its rights;
that creator must itself be controlled. It removes PUBLIC, `anon` and
`authenticated` schema access and removes the owner's global default object
grants. Private objects must be created while explicitly acting as
`weight_loss_private_owner`, or the actual creator's default privileges must be
separately configured and tested. Schema ownership alone does not determine
object defaults.

With the task-only VM and synthetic database already running, execute
`python3 scripts/test-private-schema.py`. It accepts no connection or SQL inputs;
it checks pinned files and the existing local VM/container/volume guard while
holding the task lock. It checks schema and role collisions, both application
roles' effective privileges and direct denials on synthetic objects, repeat
rejection, and transaction rollback. The test does not persist the migration or
synthetic objects; an additional absence check follows the transaction even on
SQL failure. A database with either private schema or the owner role already
present is refused. This test does not install or exercise RLS policies, JWT or
session authorization, gateway bypass protections, or guest network isolation.
Those controls remain separate work and must be verified before real data.

## Apply the local migration

With the verified task VM and synthetic database running, execute
`python3 scripts/apply-local-migrations.py`. It accepts no connection, SQL or
migration inputs, checks the exact reviewed migration bytes, holds the existing
task lock, and uses only the verified container's local PostgreSQL socket. It
creates `health`, `control`, a non-login owner and a private checksum ledger in
one transaction. A PostgreSQL transaction advisory lock also serializes
cooperating database callers. An exact repeat checks the ledger, schema/role
ownership, memberships, grants, defaults and current object inventory before
returning `unchanged`. The only approved explicit grantee on these schemas,
the ledger, its columns and row type, and the private owner's defaults is that owner.
PostgreSQL array type access follows the row type's effective permissions. Unexpected, missing or modified state fails closed.

This is a synthetic local application, not a production deployment or an RLS,
JWT, gateway or network security verification. Current inventory validation is
intentionally limited to the first migration: a later migration that adds private
objects must update and independently review the version-aware checks. The
synthetic schemas and ledger persist on the verified task volume across restarts;
this command never resets that volume. `python3
scripts/test-local-migration-application.py` checks conflict detection using
rolled-back transactions against the applied synthetic state. The earlier
`test-private-schema.py` tests initial creation and refuses a database after this
migration has been durably applied, because it will not adopt existing names.

The development volume required a one-time synthetic ledger type ACL correction
when this check was added. Its [repair evidence](evidence/local-ledger-type-acl-repair.md)
records the verified before/after state and fixed transaction. The repair refuses
unexpected state and is not a production migration.
