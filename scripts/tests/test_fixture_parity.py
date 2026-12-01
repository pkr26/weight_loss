"""Exercise the actual parity CLI on disposable fixture trees."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
NAMES = ("fast-end.json", "fast-end-identical-retry.json", "fast-end-local-dependency.json",
         "fast-end-no-reason.json", "fast-end-no-reason-identical-retry.json")
CANONICAL = Path("Contracts/v1/fixtures")
BUNDLED = Path("frontend/Packages/ProductCore/Tests/DomainTypesTests/Fixtures")


class FixtureParityTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="fixture-parity-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        (self.root / "scripts").mkdir()
        shutil.copyfile(ROOT / "scripts/check_fixture_parity.py", self.root / "scripts/check_fixture_parity.py")
        for relative in (CANONICAL, BUNDLED):
            (self.root / relative).mkdir(parents=True)
            for name in NAMES:
                shutil.copyfile(ROOT / relative / name, self.root / relative / name)

    def run_guard(self):
        return subprocess.run([sys.executable, "-I", "-B", str(self.root / "scripts/check_fixture_parity.py")],
                              capture_output=True, text=True, check=False)

    def test_real_canonical_and_bundled_fixtures_match(self):
        result = self.run_guard()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("match canonical bytes", result.stdout)

    def test_each_disposable_mutation_and_missing_copy_fails(self):
        for name in NAMES:
            with self.subTest(name=name, kind="mutation"):
                target = self.root / BUNDLED / name
                target.write_bytes(target.read_bytes() + b" ")
                result = self.run_guard()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("differ", result.stderr)
                shutil.copyfile(self.root / CANONICAL / name, target)
            with self.subTest(name=name, kind="missing"):
                target.unlink()
                self.assertNotEqual(self.run_guard().returncode, 0)
                shutil.copyfile(self.root / CANONICAL / name, target)
            with self.subTest(name=name, kind="canonical mutation"):
                source = self.root / CANONICAL / name
                source.write_bytes(source.read_bytes() + b" ")
                self.assertNotEqual(self.run_guard().returncode, 0)
                shutil.copyfile(self.root / BUNDLED / name, source)
            with self.subTest(name=name, kind="canonical missing"):
                source.unlink()
                self.assertNotEqual(self.run_guard().returncode, 0)
                shutil.copyfile(self.root / BUNDLED / name, source)

    def test_extra_and_symlink_resources_fail(self):
        extra = self.root / BUNDLED / "unexpected.json"
        extra.write_text("{}")
        self.assertNotEqual(self.run_guard().returncode, 0)
        extra.unlink()
        target = self.root / BUNDLED / NAMES[0]
        target.unlink()
        target.symlink_to(self.root / CANONICAL / NAMES[0])
        self.assertNotEqual(self.run_guard().returncode, 0)

    def test_unreadable_fixture_fails_when_permissions_are_enforced(self):
        target = self.root / BUNDLED / NAMES[0]
        target.chmod(0)
        try:
            if os.access(target, os.R_OK):
                self.skipTest("Current user can read mode-000 files.")
            self.assertNotEqual(self.run_guard().returncode, 0)
        finally:
            target.chmod(0o600)


if __name__ == "__main__":
    unittest.main()
