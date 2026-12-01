"""Guard and atomicity checks for the one-time synthetic ledger correction."""
import contextlib
import importlib.util
import io
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
spec = importlib.util.spec_from_file_location('ledger_repair', SCRIPTS / 'repair-local-ledger-type-acl.py')
repair = importlib.util.module_from_spec(spec)
spec.loader.exec_module(repair)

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

class RepairTests(unittest.TestCase):
    def test_correction_and_full_audit_share_one_guarded_transaction(self):
        calls = []
        def executor(args, **kwargs):
            calls.append((args, kwargs))
            return subprocess.CompletedProcess(args, 0, 'unchanged\n', '')
        guard = FakeGuard()
        with contextlib.redirect_stdout(io.StringIO()):
            repair.run(guard, executor)
        self.assertEqual(guard.steps, ['pins', 'lock', 'load', 'verify'])
        args, opts = calls[0]
        self.assertEqual(args[:4], ['/synthetic/tools/bin/docker', 'exec', '-i', 'verified-container-id'])
        self.assertIn('--host=/var/run/postgresql', args)
        self.assertEqual(opts['env']['DOCKER_HOST'], 'unix:///synthetic/isolated.sock')
        sql = opts['input']
        self.assertTrue(sql.startswith('BEGIN;'))
        self.assertTrue(sql.endswith('COMMIT;\n'))
        self.assertLess(sql.index('pg_advisory_xact_lock'), sql.index('REVOKE ALL ON TYPE'))
        self.assertLess(sql.index('REVOKE ALL ON TYPE'), sql.index('DO $application$'))
        self.assertIn('t.typacl IS NULL', sql)

    def test_changed_audit_is_rejected_before_engine_access(self):
        guard = FakeGuard()
        with patch.object(repair, 'APPLICATION_SHA256', '0' * 64):
            with self.assertRaisesRegex(repair.Refused, 'repair pin'):
                repair.run(guard)
        self.assertEqual(guard.steps, [])

    def test_failure_does_not_claim_success(self):
        def executor(args, **kwargs): return subprocess.CompletedProcess(args, 1, '', 'synthetic error')
        with self.assertRaisesRegex(repair.Refused, 'transaction not confirmed'):
            repair.run(FakeGuard(), executor)

if __name__ == '__main__':
    unittest.main()
