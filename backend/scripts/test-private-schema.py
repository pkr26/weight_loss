#!/usr/bin/env python3
"""Run only the pinned synthetic migration test, inside the guarded local VM."""
import hashlib
from pathlib import Path
import subprocess
import sys

from local_backend import BACKEND, Guard, Refused, require

MIGRATION = BACKEND / 'supabase/migrations/20261130000000_private_schema_foundation.sql'
TEST = BACKEND / 'supabase/tests/private_schema_foundation.sql'
MIGRATION_SHA256 = '4b3aeaa890dbbd9447c724e54d6082cb4e7f980a9428372ad00a51db0d0dcbcd'
TEST_SHA256 = 'c33e49b3f4ff7d21cc75dd5e59c340a94397a6db42a812222e5fe600361ac0d8'
ABSENCE = "SELECT (EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'weight_loss_private_owner'))::int || '|' || (EXISTS (SELECT 1 FROM pg_namespace WHERE nspname IN ('health', 'control')))::int;\n"

def pinned_text(path, expected):
    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == expected, 'Migration test input does not match its review pin.')
    return data.decode('utf-8')

def run(guard, executor=subprocess.run):
    migration = pinned_text(MIGRATION, MIGRATION_SHA256)
    tests = pinned_text(TEST, TEST_SHA256)
    guard.pins()
    guard.lock()
    marker = guard.load()
    item = guard.verify(marker)
    require(item is not None and item['State']['Health']['Status'] == 'healthy', 'Task database is not healthy.')
    # No arbitrary SQL, URL, container or credentials are accepted from CLI/env.
    env = guard.task_env()
    env['DOCKER_HOST'] = 'unix://' + str(guard.socket)
    args = [str(guard.tools / 'bin/docker'), 'exec', '-i', item['Id'], '/usr/bin/env', '-i', 'PATH=/usr/bin:/bin', 'HOME=/tmp', '/usr/bin/psql', '-X', '--host=/var/run/postgresql', '--port=5432', '--no-password', '--quiet', '--tuples-only', '--no-align', '--set=ON_ERROR_STOP=1', '--username=postgres', '--dbname=postgres']
    def query(sql):
        try:
            result = executor(args, env=env, input=sql, text=True, capture_output=True, check=False)
        except OSError:
            raise Refused('Could not run the guarded synthetic SQL test.') from None
        return result
    before = query(ABSENCE)
    require(before.returncode == 0 and before.stdout.strip() == '0|0', 'Private names already exist or cannot be inspected; refusing to adopt them.')
    collision = """
DO $collision$
DECLARE schema_name text;
BEGIN
    FOREACH schema_name IN ARRAY ARRAY['health', 'control'] LOOP
        EXECUTE format('CREATE SCHEMA %I', schema_name);
        BEGIN
            EXECUTE $migration_sql$\n""" + migration + "\n$migration_sql$;\n" + """
            RAISE EXCEPTION 'migration unexpectedly adopted an existing schema';
        EXCEPTION WHEN duplicate_schema THEN NULL;
        END;
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'weight_loss_private_owner') THEN
            RAISE EXCEPTION 'failed migration left an owner role';
        END IF;
        EXECUTE format('DROP SCHEMA %I', schema_name);
    END LOOP;
END
$collision$;
"""
    repeat = """
DO $repeat$
BEGIN
    BEGIN
        EXECUTE $migration_sql$\n""" + migration + "\n$migration_sql$;\n" + """
        RAISE EXCEPTION 'repeating the migration unexpectedly succeeded';
    EXCEPTION WHEN duplicate_object THEN NULL;
    END;
END
$repeat$;
"""
    result = query('BEGIN;\n' + collision + '\n' + migration + '\n' + tests + '\n' + repeat + '\nROLLBACK;\n')
    after = query(ABSENCE)
    require(after.returncode == 0 and after.stdout.strip() == '0|0', 'Rollback verification failed; manual inspection required.')
    require(result.returncode == 0, 'Synthetic schema tests failed; transaction rollback was verified.')
    print('Private schema migration, role denials, collision/repeat rejection and rollback passed (synthetic data only).')

if __name__ == '__main__':
    try:
        require(len(sys.argv) == 1, 'This test accepts no arguments.')
        run(Guard())
    except (Refused, OSError, ValueError, KeyError, TypeError) as error:
        print(str(error) if isinstance(error, Refused) else 'Task verification failed; manual inspection required.', file=sys.stderr)
        sys.exit(1)
