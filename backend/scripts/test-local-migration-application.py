#!/usr/bin/env python3
"""Transactional adversarial checks for the task-only migration application."""
import importlib.util
from pathlib import Path
import subprocess
import sys

from local_backend import BACKEND, Guard, Refused, require

APPLICATION = BACKEND / 'scripts/apply-local-migrations.py'
spec = importlib.util.spec_from_file_location('local_migration_application', APPLICATION)
app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)

CASES = (
    ('checksum conflict', "SET LOCAL ROLE weight_loss_private_owner; UPDATE weight_loss_migration_history.applied SET checksum='synthetic-conflict'; RESET ROLE;"),
    ('extra ledger row', "SET LOCAL ROLE weight_loss_private_owner; INSERT INTO weight_loss_migration_history.applied VALUES ('unexpected','synthetic'); RESET ROLE;"),
    ('malformed ledger', 'SET LOCAL ROLE weight_loss_private_owner; ALTER TABLE weight_loss_migration_history.applied ADD COLUMN unexpected text; RESET ROLE;'),
    ('extra ledger index', 'SET LOCAL ROLE weight_loss_private_owner; CREATE INDEX unexpected ON weight_loss_migration_history.applied (checksum); RESET ROLE;'),
    ('extra ledger function', "SET LOCAL ROLE weight_loss_private_owner; CREATE FUNCTION weight_loss_migration_history.unexpected() RETURNS integer LANGUAGE sql AS 'SELECT 1'; RESET ROLE;"),
    ('ledger row policy drift', 'SET LOCAL ROLE weight_loss_private_owner; ALTER TABLE weight_loss_migration_history.applied ENABLE ROW LEVEL SECURITY; RESET ROLE;'),
    ('ledger column grant', 'SET LOCAL ROLE weight_loss_private_owner; GRANT SELECT (checksum) ON TABLE weight_loss_migration_history.applied TO anon; RESET ROLE;'),
    ('ledger inherited column grant', 'CREATE ROLE wlp1_test_column_grantee NOLOGIN; GRANT wlp1_test_column_grantee TO anon; SET LOCAL ROLE weight_loss_private_owner; GRANT SELECT (checksum) ON TABLE weight_loss_migration_history.applied TO wlp1_test_column_grantee; RESET ROLE;'),
    ('ledger PUBLIC column grant', 'SET LOCAL ROLE weight_loss_private_owner; GRANT SELECT (checksum) ON TABLE weight_loss_migration_history.applied TO PUBLIC; RESET ROLE;'),
    ('ledger inherited child', 'GRANT CREATE ON SCHEMA public TO weight_loss_private_owner; SET LOCAL ROLE weight_loss_private_owner; CREATE TABLE public.wlp1_test_child () INHERITS (weight_loss_migration_history.applied); RESET ROLE;'),
    ('ledger inherited parent', 'GRANT CREATE ON SCHEMA public TO weight_loss_private_owner; SET LOCAL ROLE weight_loss_private_owner; CREATE TABLE public.wlp1_test_parent (migration_id text NOT NULL, checksum text NOT NULL); ALTER TABLE weight_loss_migration_history.applied INHERIT public.wlp1_test_parent; RESET ROLE;'),
    ('unrelated role ledger table grant', 'CREATE ROLE wlp1_test_unrelated NOLOGIN; SET LOCAL ROLE weight_loss_private_owner; GRANT SELECT ON TABLE weight_loss_migration_history.applied TO wlp1_test_unrelated; RESET ROLE;'),
    ('unrelated role ledger column grant', 'CREATE ROLE wlp1_test_unrelated NOLOGIN; SET LOCAL ROLE weight_loss_private_owner; GRANT SELECT (checksum) ON TABLE weight_loss_migration_history.applied TO wlp1_test_unrelated; RESET ROLE;'),
    ('unrelated role schema grant', 'CREATE ROLE wlp1_test_unrelated NOLOGIN; SET LOCAL ROLE weight_loss_private_owner; GRANT USAGE ON SCHEMA health TO wlp1_test_unrelated; RESET ROLE;'),
    ('unrelated role global default grant', 'CREATE ROLE wlp1_test_unrelated NOLOGIN; SET LOCAL ROLE weight_loss_private_owner; ALTER DEFAULT PRIVILEGES GRANT EXECUTE ON FUNCTIONS TO wlp1_test_unrelated; RESET ROLE;'),
    ('unrelated role schema default grant', 'CREATE ROLE wlp1_test_unrelated NOLOGIN; SET LOCAL ROLE weight_loss_private_owner; ALTER DEFAULT PRIVILEGES IN SCHEMA health GRANT SELECT ON TABLES TO wlp1_test_unrelated; RESET ROLE;'),
    ('unrelated role row type grant', 'CREATE ROLE wlp1_test_unrelated NOLOGIN; SET LOCAL ROLE weight_loss_private_owner; GRANT USAGE ON TYPE weight_loss_migration_history.applied TO wlp1_test_unrelated; RESET ROLE;'),
    ('PUBLIC row type grant', "SET LOCAL ROLE weight_loss_private_owner; GRANT USAGE ON TYPE weight_loss_migration_history.applied TO PUBLIC; RESET ROLE; DO $check_type$ BEGIN IF NOT has_type_privilege('anon', 'weight_loss_migration_history.applied[]', 'USAGE') THEN RAISE EXCEPTION 'expected delegated array grant'; END IF; END $check_type$;"),
    ('ledger PUBLIC grant', 'SET LOCAL ROLE weight_loss_private_owner; GRANT SELECT ON TABLE weight_loss_migration_history.applied TO PUBLIC; RESET ROLE;'),
    ('unexpected owner login', 'ALTER ROLE weight_loss_private_owner LOGIN;'),
    ('extra application object', 'SET LOCAL ROLE weight_loss_private_owner; CREATE TABLE health.synthetic_unexpected (id integer); RESET ROLE;'),
    ('schema grant', 'SET LOCAL ROLE weight_loss_private_owner; GRANT USAGE ON SCHEMA health TO anon; RESET ROLE;'),
    ('default grant', 'SET LOCAL ROLE weight_loss_private_owner; ALTER DEFAULT PRIVILEGES GRANT EXECUTE ON FUNCTIONS TO PUBLIC; RESET ROLE;'),
    ('inherited schema grant', 'CREATE ROLE wlp1_test_grantee NOLOGIN; GRANT wlp1_test_grantee TO anon; SET LOCAL ROLE weight_loss_private_owner; GRANT USAGE ON SCHEMA control TO wlp1_test_grantee; RESET ROLE;'),
    ('owner membership', 'GRANT weight_loss_private_owner TO anon WITH SET TRUE;'),
    ('partial schema state', 'SET LOCAL ROLE weight_loss_private_owner; DROP SCHEMA control; RESET ROLE;'),
    ('partial ledger state', 'SET LOCAL ROLE weight_loss_private_owner; DROP TABLE weight_loss_migration_history.applied; RESET ROLE;'),
)


def run(guard, executor=subprocess.run):
    migration = app.migration_bytes()
    statement = app.application_statement(migration)
    require('$case_sql$' not in statement, 'Migration has an invalid test delimiter.')
    guard.pins(); guard.lock()
    marker = guard.load(); item = guard.verify(marker)
    require(item is not None and item['State']['Health']['Status'] == 'healthy', 'Task database is not healthy.')
    env = guard.task_env(); env['DOCKER_HOST'] = 'unix://' + str(guard.socket)
    args = [str(guard.tools / 'bin/docker'), 'exec', '-i', item['Id'], '/usr/bin/env', '-i', 'PATH=/usr/bin:/bin', 'HOME=/tmp', '/usr/bin/psql', '-X', '--host=/var/run/postgresql', '--port=5432', '--no-password', '--quiet', '--tuples-only', '--no-align', '--set=ON_ERROR_STOP=1', '--username=postgres', '--dbname=postgres']
    # Exercise first application and a real failed first transaction with distinct,
    # synthetic-only names; rollback leaves the reviewed migration untouched.
    clone = (statement.replace('weight_loss_private_owner', 'wlp1_test_owner')
             .replace('weight_loss_migration_history', 'wlp1_test_history')
             .replace('health', 'wlp1_test_health').replace('control', 'wlp1_test_control'))
    absence = "SELECT (EXISTS (SELECT 1 FROM pg_catalog.pg_roles WHERE rolname='wlp1_test_owner'))::int || '|' || (EXISTS (SELECT 1 FROM pg_catalog.pg_namespace WHERE nspname IN ('wlp1_test_history','wlp1_test_health','wlp1_test_control')))::int;"
    def query(sql):
        try:
            return executor(args, env=env, input=sql, text=True, capture_output=True, check=False)
        except OSError:
            raise Refused('Could not run guarded migration conflict tests.') from None
    before = query(absence)
    require(before.returncode == 0 and before.stdout.strip() == '0|0', 'Synthetic test names exist; refusing to adopt them.')
    failure = query('BEGIN; SET LOCAL search_path=pg_catalog;\n' + clone + '\nSELECT 1/0; COMMIT;\n')
    require(failure.returncode != 0, 'Injected first-application failure unexpectedly committed.')
    after_failure = query(absence)
    require(after_failure.returncode == 0 and after_failure.stdout.strip() == '0|0', 'Failed first-application rollback could not be verified.')
    expect_rejection = """
DO $case$
BEGIN
    BEGIN
        EXECUTE $case_sql$\n""" + statement + "\n$case_sql$;\n" + """
        RAISE EXCEPTION 'conflicting state unexpectedly accepted';
    EXCEPTION WHEN SQLSTATE 'WLP01' THEN NULL;
    END;
END
$case$;
"""
    chunks = ["BEGIN; SET LOCAL search_path=pg_catalog;\n" + clone +
              "\nSELECT pg_catalog.current_setting('weight_loss.migration_result') || '|' || pg_catalog.has_type_privilege('anon','wlp1_test_history.applied','USAGE')::text || '|' || pg_catalog.has_type_privilege('anon','wlp1_test_history.applied[]','USAGE')::text;\n" +
              clone + "\nSELECT pg_catalog.current_setting('weight_loss.migration_result'); ROLLBACK;\n"]
    for _, setup in CASES:
        chunks.append('BEGIN; SET LOCAL search_path=pg_catalog;\n' + setup + '\n' + expect_rejection + '\nROLLBACK;\n')
    # A clean repeat after all rollbacks proves their effects did not persist.
    chunks.append("BEGIN; SET LOCAL search_path=pg_catalog;\n" + statement + "\nSELECT pg_catalog.current_setting('weight_loss.migration_result'); COMMIT;\n")
    result = query(''.join(chunks))
    require(result.returncode == 0 and result.stdout.strip() == 'applied|false|false\nunchanged\nunchanged', 'Migration creation, conflict or rollback test failed; inspect task database.')
    after = query(absence)
    require(after.returncode == 0 and after.stdout.strip() == '0|0', 'Synthetic first-application rollback could not be verified.')
    print(f'First apply, failed-apply rollback, and {len(CASES)} transactional conflict tests passed; exact repeat unchanged.')


if __name__ == '__main__':
    try:
        require(len(sys.argv) == 1, 'This test accepts no arguments.')
        run(Guard())
    except (Refused, OSError, ValueError, KeyError, TypeError) as error:
        print(str(error) if isinstance(error, Refused) else 'Task verification failed; manual inspection required.', file=sys.stderr)
        sys.exit(1)
