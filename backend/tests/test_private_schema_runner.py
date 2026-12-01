"""Offline safety tests; live SQL behavior is exercised by the guarded runner."""
import importlib.util
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location('schema_runner', SCRIPTS / 'test-private-schema.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class FakeGuard:
    def __init__(self):
        self.steps = []
        self.socket = Path('/synthetic/task.sock')
        self.tools = Path('/synthetic/tools')
    def pins(self): self.steps.append('pins')
    def lock(self): self.steps.append('lock')
    def load(self): self.steps.append('load'); return {'marker': 'synthetic'}
    def verify(self, marker):
        self.steps.append('verify')
        return {'Id': 'verified-container-id', 'State': {'Health': {'Status': 'healthy'}}}
    def task_env(self):
        return {'HOME': '/synthetic/private-home', 'DOCKER_CONFIG': '/synthetic/config'}

class RunnerTests(unittest.TestCase):
    def execute(self, results):
        calls = []
        def executor(args, **kwargs):
            calls.append((args, kwargs))
            return subprocess.CompletedProcess(args, *results[len(calls) - 1])
        return executor, calls

    def test_fixed_verified_container_and_transactional_test_only(self):
        guard = FakeGuard()
        execute, calls = self.execute([(0, '0|0\n', ''), (0, '', ''), (0, '0|0\n', '')])
        module.run(guard, execute)
        self.assertEqual(guard.steps, ['pins', 'lock', 'load', 'verify'])
        self.assertEqual(len(calls), 3)
        for args, kwargs in calls:
            self.assertEqual(args[:4], ['/synthetic/tools/bin/docker', 'exec', '-i', 'verified-container-id'])
            self.assertIn('--dbname=postgres', args)
            self.assertEqual(kwargs['env']['HOME'], '/synthetic/private-home')
            self.assertEqual(kwargs['env']['DOCKER_HOST'], 'unix:///synthetic/task.sock')
            self.assertNotIn('SUPABASE_ACCESS_TOKEN', kwargs['env'])
        self.assertTrue(calls[1][1]['input'].startswith('BEGIN;\n'))
        self.assertTrue(calls[1][1]['input'].endswith('ROLLBACK;\n'))
        self.assertIn('migration unexpectedly adopted an existing schema', calls[1][1]['input'])
        self.assertIn('repeating the migration unexpectedly succeeded', calls[1][1]['input'])

    def test_existing_names_cause_refusal_before_migration(self):
        execute, calls = self.execute([(0, '1|0\n', '')])
        with self.assertRaisesRegex(module.Refused, 'already exist'):
            module.run(FakeGuard(), execute)
        self.assertEqual(len(calls), 1)

    def test_failed_test_still_checks_rollback(self):
        execute, calls = self.execute([(0, '0|0\n', ''), (1, '', 'synthetic-error'), (0, '0|0\n', '')])
        with self.assertRaisesRegex(module.Refused, 'rollback was verified'):
            module.run(FakeGuard(), execute)
        self.assertEqual(len(calls), 3)

    def test_unverified_rollback_is_reported(self):
        execute, calls = self.execute([(0, '0|0\n', ''), (1, '', ''), (0, '1|1\n', '')])
        with self.assertRaisesRegex(module.Refused, 'Rollback verification failed'):
            module.run(FakeGuard(), execute)
        self.assertEqual(len(calls), 3)

    def test_input_pin_checked_before_any_engine_access(self):
        guard = FakeGuard()
        with patch.object(module, 'MIGRATION_SHA256', '0' * 64):
            with self.assertRaisesRegex(module.Refused, 'review pin'):
                module.run(guard)
        self.assertEqual(guard.steps, [])

if __name__ == '__main__':
    unittest.main()
