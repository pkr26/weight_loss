#!/usr/bin/env python3
"""One-time repair for this task's synthetic ledger created before the ACL fix."""
import hashlib
import importlib.util
import subprocess
import sys

from local_backend import BACKEND, Guard, Refused, require

APPLICATION = BACKEND / 'scripts/apply-local-migrations.py'
APPLICATION_SHA256 = 'ab92fd49eb5e09df250f0183fb1498b64d046ed3575c57d10d373cba8b65ea7a'

PRECONDITION_AND_REVOKE = r"""
DO $repair$
DECLARE owner_oid oid; ledger_oid oid; row_type oid; array_type oid;
BEGIN
    PERFORM pg_catalog.pg_advisory_xact_lock(1471981331, 402691);
    SELECT oid INTO owner_oid FROM pg_catalog.pg_roles WHERE rolname='weight_loss_private_owner';
    SELECT c.oid,c.reltype INTO ledger_oid,row_type FROM pg_catalog.pg_class c
      JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
      WHERE n.nspname='weight_loss_migration_history' AND c.relname='applied'
        AND c.relkind='r' AND c.relowner=owner_oid;
    SELECT t.typarray INTO array_type FROM pg_catalog.pg_type t
      WHERE t.oid=row_type AND t.typrelid=ledger_oid AND t.typowner=owner_oid AND t.typacl IS NULL;
    IF owner_oid IS NULL OR ledger_oid IS NULL OR array_type IS NULL OR NOT EXISTS (
        SELECT 1 FROM pg_catalog.pg_type t WHERE t.oid=array_type AND t.typelem=row_type
          AND t.typowner=owner_oid AND t.typacl IS NULL
    ) OR NOT pg_catalog.has_type_privilege('anon', row_type, 'USAGE')
      OR NOT pg_catalog.has_type_privilege('anon', array_type, 'USAGE') THEN
        RAISE EXCEPTION 'Synthetic ledger is not in the exact pre-repair type state';
    END IF;
    SET LOCAL ROLE weight_loss_private_owner;
    REVOKE ALL ON TYPE weight_loss_migration_history.applied FROM PUBLIC, anon, authenticated;
    RESET ROLE;
END
$repair$;
"""


def run(guard, executor=subprocess.run):
    require(hashlib.sha256(APPLICATION.read_bytes()).hexdigest() == APPLICATION_SHA256, 'Migration audit does not match its repair pin.')
    spec = importlib.util.spec_from_file_location('local_migration_application', APPLICATION)
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    migration = app.migration_bytes()
    audit = app.application_statement(migration)
    guard.pins(); guard.lock(); item = guard.verify(guard.load())
    require(item is not None and item['State']['Health']['Status'] == 'healthy', 'Task database is not healthy.')
    env = guard.task_env(); env['DOCKER_HOST'] = 'unix://' + str(guard.socket)
    args = [str(guard.tools / 'bin/docker'), 'exec', '-i', item['Id'], '/usr/bin/env', '-i', 'PATH=/usr/bin:/bin', 'HOME=/tmp', '/usr/bin/psql', '-X', '--host=/var/run/postgresql', '--port=5432', '--no-password', '--quiet', '--tuples-only', '--no-align', '--set=ON_ERROR_STOP=1', '--username=postgres', '--dbname=postgres']
    sql = 'BEGIN; SET LOCAL search_path=pg_catalog;\n' + PRECONDITION_AND_REVOKE + '\n' + audit + "\nSELECT pg_catalog.current_setting('weight_loss.migration_result'); COMMIT;\n"
    try:
        result = executor(args, env=env, input=sql, text=True, capture_output=True, check=False)
    except OSError:
        raise Refused('Could not run the local synthetic ledger correction.') from None
    require(result.returncode == 0 and result.stdout.strip() == 'unchanged', 'Repair refused or failed; transaction not confirmed. Inspect task database.')
    print('Verified prior implicit PUBLIC row/array type access and corrected the row type; full migration audit passed atomically.')

if __name__ == '__main__':
    try:
        require(len(sys.argv) == 1, 'This operation accepts no arguments.')
        run(Guard())
    except (Refused, OSError, ValueError, KeyError, TypeError) as error:
        print(str(error) if isinstance(error, Refused) else 'Task verification failed; manual inspection required.', file=sys.stderr)
        sys.exit(1)
