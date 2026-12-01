"""Offline checks for the pinned, isolated migration application command."""
import importlib.util
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location('migration_apply', SCRIPTS / 'apply-local-migrations.py')
app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)

class FakeGuard:
    def __init__(self):
        self.steps = []
        self.socket = Path('/synthetic/isolated.sock')
        self.tools = Path('/synthetic/tools')
    def pins(self): self.steps.append('pins')
    def lock(self): self.steps.append('lock')
    def load(self): self.steps.append('load'); return {'marker': 'synthetic'}
    def verify(self, marker):
        self.steps.append('verify')
        return {'Id': 'verified-container-id', 'State': {'Health': {'Status': 'healthy'}}}
    def task_env(self): return {'HOME': '/synthetic/private-home'}

class ApplicationRunnerTests(unittest.TestCase):
    def test_transaction_targets_only_verified_container_and_socket(self):
        calls = []
        def executor(args, **kwargs):
            calls.append((args, kwargs))
            return subprocess.CompletedProcess(args, 0, 'applied\n', '')
        guard = FakeGuard()
        app.run(guard, executor)
        self.assertEqual(guard.steps, ['pins', 'lock', 'load', 'verify'])
        args, opts = calls[0]
        self.assertEqual(args[:4], ['/synthetic/tools/bin/docker', 'exec', '-i', 'verified-container-id'])
        self.assertIn('--host=/var/run/postgresql', args)
        self.assertIn('--dbname=postgres', args)
        self.assertEqual(opts['env']['DOCKER_HOST'], 'unix:///synthetic/isolated.sock')
        self.assertEqual(opts['env']['HOME'], '/synthetic/private-home')
        self.assertNotIn('SUPABASE_ACCESS_TOKEN', opts['env'])
        sql = opts['input']
        self.assertTrue(sql.startswith('BEGIN;\nSET LOCAL search_path = pg_catalog;'))
        self.assertTrue(sql.endswith('COMMIT;\n'))
        self.assertLess(sql.index('pg_advisory_xact_lock'), sql.index("to_regrole('weight_loss_private_owner')"))
        self.assertIn(app.MIGRATION_SHA256, sql)
        self.assertIn('weight_loss_migration_history.applied', sql)

    def test_wrong_migration_bytes_refuse_before_engine_access(self):
        guard = FakeGuard()
        with patch.object(app, 'MIGRATION_SHA256', '0' * 64):
            with self.assertRaisesRegex(app.Refused, 'review pin'):
                app.run(guard)
        self.assertEqual(guard.steps, [])

    def test_database_failure_is_not_reported_as_success(self):
        def executor(args, **kwargs): return subprocess.CompletedProcess(args, 1, '', 'synthetic error')
        with self.assertRaisesRegex(app.Refused, 'transaction not confirmed'):
            app.run(FakeGuard(), executor)

    def test_unexpected_result_is_not_reported_as_success(self):
        def executor(args, **kwargs): return subprocess.CompletedProcess(args, 0, 'unexpected\n', '')
        with self.assertRaisesRegex(app.Refused, 'transaction not confirmed'):
            app.run(FakeGuard(), executor)

    def test_unhealthy_or_unverified_target_never_executes_sql(self):
        guard = FakeGuard()
        guard.verify = lambda marker: {'Id': 'synthetic', 'State': {'Health': {'Status': 'unhealthy'}}}
        calls = []
        with self.assertRaisesRegex(app.Refused, 'not healthy'):
            app.run(guard, lambda *args, **kwargs: calls.append(args))
        self.assertEqual(calls, [])

if __name__ == '__main__':
    unittest.main()
