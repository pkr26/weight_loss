#!/usr/bin/env python3
"""Apply the pinned synthetic-only local migration; no remote targets or reset."""
import hashlib
import subprocess
import sys
from pathlib import Path

from local_backend import BACKEND, Guard, Refused, require

MIGRATION = BACKEND / 'supabase/migrations/20261130000000_private_schema_foundation.sql'
MIGRATION_ID = '20261130000000_private_schema_foundation'
MIGRATION_SHA256 = '4b3aeaa890dbbd9447c724e54d6082cb4e7f980a9428372ad00a51db0d0dcbcd'


def migration_bytes():
    data = MIGRATION.read_bytes()
    require(hashlib.sha256(data).hexdigest() == MIGRATION_SHA256, 'Migration does not match its review pin.')
    return data.decode('utf-8')


def application_statement(migration):
    # The migration bytes are pinned before insertion, and neither identifier is user supplied.
    require('$migration_sql$' not in migration, 'Migration has an invalid delimiter.')
    return r"""
DO $application$
DECLARE
    owner_oid oid;
    ledger_oid oid;
    row_type_oid oid;
    array_type_oid oid;
    role_name text;
    schema_name text;
    priv text;
    applied boolean := false;
BEGIN
    -- Lock before observing migration state, including for callers outside this wrapper.
    PERFORM pg_catalog.pg_advisory_xact_lock(1471981331, 402691);
    owner_oid := pg_catalog.to_regrole('weight_loss_private_owner');
    IF owner_oid IS NULL AND pg_catalog.to_regnamespace('health') IS NULL
       AND pg_catalog.to_regnamespace('control') IS NULL
       AND pg_catalog.to_regnamespace('weight_loss_migration_history') IS NULL THEN
        EXECUTE $migration_sql$
""" + migration + r"""
$migration_sql$;
        CREATE SCHEMA weight_loss_migration_history AUTHORIZATION weight_loss_private_owner;
        SET LOCAL ROLE weight_loss_private_owner;
        REVOKE ALL ON SCHEMA weight_loss_migration_history FROM PUBLIC, anon, authenticated;
        CREATE TABLE weight_loss_migration_history.applied (
            migration_id text PRIMARY KEY,
            checksum text NOT NULL
        );
        REVOKE ALL ON TABLE weight_loss_migration_history.applied FROM PUBLIC, anon, authenticated;
        -- Table row types have independent PUBLIC USAGE defaults in PostgreSQL.
        -- PostgreSQL arrays delegate their effective privileges to the element.
        REVOKE ALL ON TYPE weight_loss_migration_history.applied FROM PUBLIC, anon, authenticated;
        INSERT INTO weight_loss_migration_history.applied VALUES ('""" + MIGRATION_ID + r"""', '""" + MIGRATION_SHA256 + r"""');
        RESET ROLE;
        applied := true;
    END IF;

    SELECT oid INTO owner_oid FROM pg_catalog.pg_roles
    WHERE rolname = 'weight_loss_private_owner'
      AND NOT rolcanlogin AND NOT rolsuper AND NOT rolcreatedb
      AND NOT rolcreaterole AND NOT rolinherit AND NOT rolreplication AND NOT rolbypassrls;
    IF owner_oid IS NULL OR EXISTS (
        SELECT 1 FROM pg_catalog.pg_auth_members m
        WHERE (m.roleid = owner_oid AND (m.member <> (SELECT oid FROM pg_catalog.pg_roles WHERE rolname = current_user)
                  OR m.inherit_option)) OR m.member = owner_oid
    ) OR NOT EXISTS (
        SELECT 1 FROM pg_catalog.pg_auth_members m
        WHERE m.roleid = owner_oid AND m.member = (SELECT oid FROM pg_catalog.pg_roles WHERE rolname = current_user)
          AND m.set_option AND NOT m.inherit_option
    ) THEN
        RAISE EXCEPTION USING ERRCODE = 'WLP01', MESSAGE = 'Private owner identity or membership mismatch';
    END IF;

    FOREACH schema_name IN ARRAY ARRAY['health','control','weight_loss_migration_history'] LOOP
        IF NOT EXISTS (SELECT 1 FROM pg_catalog.pg_namespace n WHERE n.nspname = schema_name AND n.nspowner = owner_oid)
           OR EXISTS (SELECT 1 FROM pg_catalog.pg_namespace n,
                 LATERAL pg_catalog.aclexplode(COALESCE(n.nspacl, pg_catalog.acldefault('n', n.nspowner))) a
                 WHERE n.nspname = schema_name AND a.grantee <> owner_oid) THEN
            RAISE EXCEPTION USING ERRCODE = 'WLP01', MESSAGE = 'Private schema identity or grantee mismatch';
        END IF;
        FOREACH role_name IN ARRAY ARRAY['anon','authenticated'] LOOP
            IF pg_catalog.has_schema_privilege(role_name, schema_name, 'USAGE')
               OR pg_catalog.has_schema_privilege(role_name, schema_name, 'CREATE')
               OR pg_catalog.pg_has_role(role_name, 'weight_loss_private_owner', 'MEMBER') THEN
                RAISE EXCEPTION USING ERRCODE = 'WLP01', MESSAGE = 'Private schema application-role grant mismatch';
            END IF;
        END LOOP;
    END LOOP;

    -- The current bounded migration creates no application objects. Future migrations
    -- must replace this inventory rule with reviewed version-aware checks.
    IF EXISTS (SELECT 1 FROM pg_catalog.pg_class c JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname IN ('health','control'))
       OR EXISTS (SELECT 1 FROM pg_catalog.pg_proc p JOIN pg_catalog.pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname IN ('health','control'))
       OR EXISTS (SELECT 1 FROM pg_catalog.pg_type t JOIN pg_catalog.pg_namespace n ON n.oid=t.typnamespace WHERE n.nspname IN ('health','control')) THEN
        RAISE EXCEPTION USING ERRCODE = 'WLP01', MESSAGE = 'Unexpected private object inventory';
    END IF;

    -- Include built-in defaults when no row exists and any schema-specific additions.
    IF EXISTS (
        SELECT 1 FROM (VALUES ('r'::"char"),('S'::"char"),('f'::"char"),('T'::"char"),('n'::"char")) k(kind)
        LEFT JOIN pg_catalog.pg_default_acl d ON d.defaclrole=owner_oid AND d.defaclnamespace=0 AND d.defaclobjtype=k.kind
        CROSS JOIN LATERAL pg_catalog.aclexplode(COALESCE(d.defaclacl, pg_catalog.acldefault(k.kind, owner_oid))) a
        WHERE a.grantee <> owner_oid
    ) OR EXISTS (
        SELECT 1 FROM pg_catalog.pg_default_acl d CROSS JOIN LATERAL pg_catalog.aclexplode(d.defaclacl) a
        WHERE d.defaclrole=owner_oid AND d.defaclnamespace<>0 AND a.grantee <> owner_oid
    ) THEN
        RAISE EXCEPTION USING ERRCODE = 'WLP01', MESSAGE = 'Private owner default privilege mismatch';
    END IF;

    SELECT c.oid INTO ledger_oid FROM pg_catalog.pg_class c JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
    WHERE n.nspname='weight_loss_migration_history' AND c.relname='applied'
      AND c.relkind='r' AND c.relpersistence='p' AND c.relowner=owner_oid
      AND NOT c.relrowsecurity AND NOT c.relforcerowsecurity AND NOT c.relispartition;
    IF ledger_oid IS NULL OR EXISTS (SELECT 1 FROM pg_catalog.pg_attribute a WHERE a.attrelid=ledger_oid AND a.attnum>0 AND a.attisdropped)
       OR (SELECT count(*) FROM pg_catalog.pg_attribute a WHERE a.attrelid=ledger_oid AND a.attnum>0 AND NOT a.attisdropped) <> 2
       OR NOT EXISTS (SELECT 1 FROM pg_catalog.pg_attribute a WHERE a.attrelid=ledger_oid AND a.attnum=1 AND a.attname='migration_id' AND a.atttypid='pg_catalog.text'::regtype AND a.attnotnull AND NOT a.atthasdef AND a.attidentity='' AND a.attgenerated='')
       OR NOT EXISTS (SELECT 1 FROM pg_catalog.pg_attribute a WHERE a.attrelid=ledger_oid AND a.attnum=2 AND a.attname='checksum' AND a.atttypid='pg_catalog.text'::regtype AND a.attnotnull AND NOT a.atthasdef AND a.attidentity='' AND a.attgenerated='')
       OR (SELECT count(*) FROM pg_catalog.pg_constraint c WHERE c.conrelid=ledger_oid) <> 1
       OR NOT EXISTS (SELECT 1 FROM pg_catalog.pg_constraint c WHERE c.conrelid=ledger_oid AND c.contype='p' AND c.conkey=ARRAY[1]::smallint[] AND c.convalidated AND NOT c.condeferrable)
       OR EXISTS (SELECT 1 FROM pg_catalog.pg_inherits i WHERE i.inhrelid=ledger_oid OR i.inhparent=ledger_oid)
       OR EXISTS (SELECT 1 FROM pg_catalog.pg_attribute a CROSS JOIN LATERAL pg_catalog.aclexplode(a.attacl) p WHERE a.attrelid=ledger_oid AND a.attnum>0 AND p.grantee<>owner_oid)
       OR EXISTS (SELECT 1 FROM pg_catalog.pg_trigger t WHERE t.tgrelid=ledger_oid AND NOT t.tgisinternal)
       OR EXISTS (SELECT 1 FROM pg_catalog.pg_rewrite r WHERE r.ev_class=ledger_oid)
       OR EXISTS (SELECT 1 FROM pg_catalog.pg_class c JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='weight_loss_migration_history' AND c.oid<>ledger_oid AND c.oid<>(SELECT conindid FROM pg_catalog.pg_constraint WHERE conrelid=ledger_oid AND contype='p' LIMIT 1))
       OR EXISTS (SELECT 1 FROM pg_catalog.pg_proc p JOIN pg_catalog.pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname='weight_loss_migration_history')
       OR EXISTS (SELECT 1 FROM pg_catalog.pg_type t JOIN pg_catalog.pg_namespace n ON n.oid=t.typnamespace WHERE n.nspname='weight_loss_migration_history' AND t.typrelid<>ledger_oid AND t.typelem<>(SELECT c.reltype FROM pg_catalog.pg_class c WHERE c.oid=ledger_oid))
       OR EXISTS (SELECT 1 FROM pg_catalog.pg_class c CROSS JOIN LATERAL pg_catalog.aclexplode(COALESCE(c.relacl, pg_catalog.acldefault('r', c.relowner))) a WHERE c.oid=ledger_oid AND a.grantee<>owner_oid) THEN
        RAISE EXCEPTION USING ERRCODE = 'WLP01', MESSAGE = 'Migration ledger structure mismatch';
    END IF;
    SELECT c.reltype INTO row_type_oid FROM pg_catalog.pg_class c WHERE c.oid=ledger_oid;
    SELECT t.typarray INTO array_type_oid FROM pg_catalog.pg_type t
      WHERE t.oid=row_type_oid AND t.typrelid=ledger_oid AND t.typowner=owner_oid;
    IF row_type_oid IS NULL OR array_type_oid IS NULL OR NOT EXISTS (
         SELECT 1 FROM pg_catalog.pg_type t JOIN pg_catalog.pg_namespace n ON n.oid=t.typnamespace
         WHERE t.oid=array_type_oid AND t.typelem=row_type_oid AND t.typowner=owner_oid
           AND n.nspname='weight_loss_migration_history'
       ) OR EXISTS (
         SELECT 1 FROM pg_catalog.pg_type t CROSS JOIN LATERAL
           pg_catalog.aclexplode(COALESCE(t.typacl, pg_catalog.acldefault('T', t.typowner))) a
         WHERE t.oid=row_type_oid AND a.grantee<>owner_oid
       ) OR EXISTS (
         -- Array ACLs are normally NULL and their effective rights come from the row type.
         SELECT 1 FROM pg_catalog.pg_type t CROSS JOIN LATERAL pg_catalog.aclexplode(t.typacl) a
         WHERE t.oid=array_type_oid AND a.grantee<>owner_oid
       ) THEN
        RAISE EXCEPTION USING ERRCODE = 'WLP01', MESSAGE = 'Migration ledger type identity or grant mismatch';
    END IF;
    FOREACH role_name IN ARRAY ARRAY['anon','authenticated'] LOOP
        IF pg_catalog.has_type_privilege(role_name, row_type_oid, 'USAGE') OR
           pg_catalog.has_type_privilege(role_name, array_type_oid, 'USAGE') THEN
            RAISE EXCEPTION USING ERRCODE = 'WLP01', MESSAGE = 'Migration ledger type effective grant mismatch';
        END IF;
    END LOOP;
    FOREACH role_name IN ARRAY ARRAY['anon','authenticated'] LOOP
        FOREACH priv IN ARRAY ARRAY['SELECT','INSERT','UPDATE','DELETE','TRUNCATE','REFERENCES','TRIGGER'] LOOP
            IF pg_catalog.has_table_privilege(role_name, ledger_oid, priv) THEN
                RAISE EXCEPTION USING ERRCODE = 'WLP01', MESSAGE = 'Migration ledger grant mismatch';
            END IF;
        END LOOP;
        FOREACH schema_name IN ARRAY ARRAY['migration_id','checksum'] LOOP
            FOREACH priv IN ARRAY ARRAY['SELECT','INSERT','UPDATE','REFERENCES'] LOOP
                IF pg_catalog.has_column_privilege(role_name, ledger_oid, schema_name, priv) THEN
                    RAISE EXCEPTION USING ERRCODE = 'WLP01', MESSAGE = 'Migration ledger column grant mismatch';
                END IF;
            END LOOP;
        END LOOP;
    END LOOP;
    IF (SELECT count(*) FROM weight_loss_migration_history.applied) <> 1
       OR NOT EXISTS (SELECT 1 FROM weight_loss_migration_history.applied WHERE migration_id='""" + MIGRATION_ID + r"""' AND checksum='""" + MIGRATION_SHA256 + r"""') THEN
        RAISE EXCEPTION USING ERRCODE = 'WLP01', MESSAGE = 'Migration ledger content mismatch';
    END IF;
    PERFORM pg_catalog.set_config('weight_loss.migration_result', CASE WHEN applied THEN 'applied' ELSE 'unchanged' END, true);
END
$application$;
"""


def run(guard, executor=subprocess.run):
    migration = migration_bytes()
    statement = application_statement(migration)
    guard.pins()
    guard.lock()
    marker = guard.load()
    item = guard.verify(marker)
    require(item is not None and item['State']['Health']['Status'] == 'healthy', 'Task database is not healthy.')
    env = guard.task_env()
    env['DOCKER_HOST'] = 'unix://' + str(guard.socket)
    args = [str(guard.tools / 'bin/docker'), 'exec', '-i', item['Id'], '/usr/bin/env', '-i', 'PATH=/usr/bin:/bin', 'HOME=/tmp', '/usr/bin/psql', '-X', '--host=/var/run/postgresql', '--port=5432', '--no-password', '--quiet', '--tuples-only', '--no-align', '--set=ON_ERROR_STOP=1', '--username=postgres', '--dbname=postgres']
    sql = "BEGIN;\nSET LOCAL search_path = pg_catalog;\n" + statement + "\nSELECT pg_catalog.current_setting('weight_loss.migration_result');\nCOMMIT;\n"
    try:
        result = executor(args, env=env, input=sql, text=True, capture_output=True, check=False)
    except OSError:
        raise Refused('Could not run the guarded local migration.') from None
    require(result.returncode == 0 and result.stdout.strip() in ('applied', 'unchanged'), 'Migration state conflict or application failure; transaction not confirmed. Inspect task database.')
    print('Local synthetic migration:', result.stdout.strip())


if __name__ == '__main__':
    try:
        require(len(sys.argv) == 1, 'This operation accepts no arguments.')
        run(Guard())
    except (Refused, OSError, ValueError, KeyError, TypeError) as error:
        print(str(error) if isinstance(error, Refused) else 'Task verification failed; manual inspection required.', file=sys.stderr)
        sys.exit(1)
