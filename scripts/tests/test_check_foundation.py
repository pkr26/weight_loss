"""Focused tests of the offline foundation entrypoint's safety and exits."""
from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import stat
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("check_foundation", ROOT / "scripts/check_foundation.py")
foundation = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(foundation)
ORIGINAL_TEMPORARY_DIRECTORY = tempfile.TemporaryDirectory


def nested_temporary_directory(*args, **kwargs):
    # When these tests run inside the outer check sandbox, keep fake invocations
    # within its task scratch rather than creating a sibling in /private/tmp.
    kwargs["dir"] = os.environ.get("TMPDIR") or "/private/tmp"
    return ORIGINAL_TEMPORARY_DIRECTORY(*args, **kwargs)


class FoundationEntrypointTests(unittest.TestCase):
    def test_real_lock_metadata_matches_and_changed_lock_is_rejected(self):
        foundation.check_locks(ROOT)
        with tempfile.TemporaryDirectory(prefix="foundation-lock-test-") as directory:
            root = Path(directory)
            for relative in ("config/prototype-tools.lock.json", "config/toolchain.P0-apple-ci.json",
                             "backend/deno.json", "backend/deno.lock"):
                target = root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / relative, target)
            lock_path = root / "backend/deno.lock"
            data = json.loads(lock_path.read_text())
            data["npm"]["jose@6.2.18"]["integrity"] = "sha512-incorrect"
            lock_path.write_text(json.dumps(data))
            with self.assertRaises(foundation.PrerequisiteError):
                foundation.check_locks(root)

    def test_missing_deno_is_a_prerequisite_failure(self):
        with tempfile.TemporaryDirectory(prefix="foundation-missing-test-") as directory:
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                status = foundation.main(["--deno", str(Path(directory) / "missing")])
            self.assertEqual(status, 2)
            self.assertIn("Pinned Deno", stderr.getvalue())

    def test_missing_cache_is_a_prerequisite_failure(self):
        with tempfile.TemporaryDirectory(prefix="foundation-cache-test-") as directory:
            deno = Path(directory) / "deno"
            deno.write_text("synthetic")
            stderr = io.StringIO()
            with patch.object(foundation, "sha256_file", return_value=foundation.DENO_SHA256), \
                 contextlib.redirect_stderr(stderr):
                status = foundation.main(["--deno", str(deno), "--deno-cache", str(Path(directory) / "missing")])
            self.assertEqual(status, 2)
            self.assertIn("dependency cache is missing", stderr.getvalue())

    def run_mocked(self, failed_label=None, user_temp="/private/var/folders/ab/synthetic/T"):
        calls = []

        def fake_probe(command, *, env, cwd):
            if command[0] == "/usr/bin/getconf":
                return user_temp
            if command[-1] == "-version":
                return "Xcode 27.2\nBuild version 27B52"
            if command[0].endswith("/swift"):
                return "Apple Swift version 6.4.2"
            return "deno 2.9.8 (stable, release, aarch64-apple-darwin)"

        def fake_suite(label, command, *, env, cwd, restrict_writes):
            calls.append((label, command, dict(env), cwd, restrict_writes))
            return label != failed_label

        env_canary = {"SUPABASE_ACCESS_TOKEN": "SECRET_CANARY", "DENO_DIR": "/untrusted",
                      "FAST_END_FIXTURE_DIRECTORY": "/private", "HTTPS_PROXY": "https://private",
                      "WL_P2_TEST_ROOT": "/untrusted", "WL_P2_ATOMIC_TEST_ROOT": "/untrusted",
                      "WL_GUEST_IDENTITY_TEST_ROOT": "/untrusted"}
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch.dict(os.environ, env_canary), patch.object(foundation, "check_locks"), \
             patch.object(foundation.tempfile, "TemporaryDirectory", side_effect=nested_temporary_directory), \
             patch.object(foundation, "sha256_file", return_value=foundation.DENO_SHA256), \
             patch.object(Path, "is_file", return_value=True), patch.object(Path, "is_dir", return_value=True), \
             patch.object(foundation, "copy_jose_cache"), \
             patch.object(foundation, "user_temp_is_safe", side_effect=lambda path: str(path) != "/private/tmp/not-a-user-temp"), \
             patch.object(foundation, "probe", side_effect=fake_probe), \
             patch.object(foundation, "package_has_no_dependencies", return_value=True), \
             patch.object(foundation, "run_suite", side_effect=fake_suite), \
             contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            status = foundation.main(["--developer-dir", "/synthetic/Xcode/Contents/Developer",
                                      "--deno", "/synthetic/deno", "--deno-cache", "/synthetic/cache"])
        return status, calls, stdout.getvalue(), stderr.getvalue()

    def test_success_runs_all_groups_offline_without_inherited_secrets(self):
        status, calls, stdout, _ = self.run_mocked()
        self.assertEqual(status, 0)
        self.assertEqual([call[0] for call in calls], ["Plan structure", "Contract fixtures", "Bundled fixture parity",
            "Contract negative tests", "Fixture parity guard tests", "Entrypoint guard tests", "ProductCore", "ProductDesign", "ProductData", "Deno backend unit tests"])
        self.assertIn("UI, device, database integration, mutation and phase gates remain unverified", stdout)
        for label, command, env, _, restrict_writes in calls:
            self.assertNotIn("SUPABASE_ACCESS_TOKEN", env)
            self.assertNotIn("FAST_END_FIXTURE_DIRECTORY", env)
            self.assertNotIn("HTTPS_PROXY", env)
            self.assertNotEqual(env["HOME"], os.environ.get("HOME"))
            self.assertTrue(env["DENO_DIR"].endswith("/deno-cache"))
            self.assertNotEqual(env["DENO_DIR"], "/synthetic/cache")
            self.assertEqual(Path(env["CLANG_MODULE_CACHE_PATH"]).parent, Path(env["TMPDIR"]))
            fixture_parent = Path(env["WL_P2_TEST_ROOT"]).parent
            for variable in ("WL_P2_TEST_ROOT", "WL_P2_ATOMIC_TEST_ROOT", "WL_GUEST_IDENTITY_TEST_ROOT"):
                self.assertEqual(Path(env[variable]).parent, fixture_parent)
                self.assertFalse(Path(env[variable]).exists(), "scratch must be removed after the suites return")
            self.assertFalse(fixture_parent.exists())
            if label == "Deno backend unit tests":
                self.assertTrue({"--cached-only", "--frozen-lockfile", "--deny-net", "--deny-env",
                                 "--deny-run", "--deny-write", "--no-prompt"}.issubset(command))
                shared = foundation.ROOT / "backend/supabase/functions/_shared"
                self.assertCountEqual(
                    [Path(argument) for argument in command if argument.endswith("_test.ts")],
                    [shared / filename for filename in (
                        "raw_json_test.ts", "read_json_body_test.ts", "verify_identity_test.ts",
                        "session_status_test.ts", "authenticate_request_test.ts",
                    )],
                )
            if "--package-path" in command and "test" in command:
                self.assertTrue({"--disable-automatic-resolution", "--disable-prefetching", "--skip-update",
                                 "--disable-sandbox", "--cache-path", "--config-path", "--security-path"}.issubset(command))
                self.assertFalse(restrict_writes, label)
            else:
                self.assertTrue(restrict_writes, label)

    def test_failure_propagates_and_later_groups_do_not_run(self):
        status, calls, _, stderr = self.run_mocked(failed_label="ProductCore")
        self.assertEqual(status, 1)
        self.assertEqual(calls[-1][0], "ProductCore")
        self.assertNotIn("ProductDesign", [call[0] for call in calls])
        self.assertIn("subsequent checks were not run", stderr)

    def test_product_data_failure_stops_backend_and_cleans_scratch(self):
        status, calls, _, stderr = self.run_mocked(failed_label="ProductData")
        self.assertEqual(status, 1)
        self.assertEqual(calls[-1][0], "ProductData")
        self.assertNotIn("Deno backend unit tests", [call[0] for call in calls])
        self.assertFalse(Path(calls[-1][2]["TMPDIR"]).exists())
        self.assertIn("FAIL: ProductData", stderr)

    def test_fixture_parity_failure_stops_before_swift_tests(self):
        status, calls, _, stderr = self.run_mocked(failed_label="Bundled fixture parity")
        self.assertEqual(status, 1)
        self.assertEqual(calls[-1][0], "Bundled fixture parity")
        self.assertNotIn("ProductCore", [call[0] for call in calls])
        self.assertIn("FAIL: Bundled fixture parity", stderr)

    def test_unexpected_os_temporary_root_fails_before_suites(self):
        status, calls, _, stderr = self.run_mocked(user_temp="/private/tmp/not-a-user-temp")
        self.assertEqual(status, 2)
        self.assertEqual(calls, [])
        self.assertIn("temporary directory is unavailable or unsafe", stderr)

    def test_user_temp_requires_private_directory_owned_by_current_user(self):
        path = Path("/private/var/folders/ab/synthetic/T")
        def check(mode, uid):
            with patch.object(Path, "stat", return_value=types.SimpleNamespace(st_mode=mode, st_uid=uid)):
                return foundation.user_temp_is_safe(path)
        self.assertTrue(check(stat.S_IFDIR | 0o700, os.getuid()))
        self.assertFalse(check(stat.S_IFDIR | 0o755, os.getuid()))
        self.assertFalse(check(stat.S_IFDIR | 0o700, os.getuid() + 1))
        self.assertFalse(check(stat.S_IFREG | 0o600, os.getuid()))
        self.assertFalse(foundation.user_temp_is_safe(Path("/private/tmp/outside")))

    def test_product_data_manifest_allows_only_canonical_local_product_core(self):
        core = ROOT / "frontend/Packages/ProductCore"
        package = ROOT / "frontend/Packages/ProductData"
        local = {"fileSystem": [{"identity": "productcore", "path": str(core),
                                  "productFilter": None, "traits": [{"name": "default"}]}]}
        def inspect(dependencies):
            with patch.object(foundation, "probe", return_value=json.dumps({"dependencies": dependencies})):
                return foundation.package_has_no_dependencies(Path("/swift"), package, {}, ROOT,
                                                              Path("/scratch"), expected_local=core)
        self.assertTrue(inspect([local]))
        self.assertFalse(inspect([]))
        self.assertFalse(inspect([local, local]))
        self.assertFalse(inspect([{"sourceControl": [{"location": "https://invalid.example"}]}]))
        wrong = json.loads(json.dumps(local))
        wrong["fileSystem"][0]["path"] = "/outside/ProductCore"
        self.assertFalse(inspect([wrong]))
        malformed = json.loads(json.dumps(local))
        malformed["fileSystem"][0]["unexpected"] = True
        self.assertFalse(inspect([malformed]))
        with patch.object(foundation, "probe", return_value="not json"):
            with self.assertRaises(foundation.PrerequisiteError):
                foundation.package_has_no_dependencies(Path("/swift"), package, {}, ROOT,
                                                       Path("/scratch"), expected_local=core)

    def test_new_swift_dependency_fails_closed_before_tests(self):
        with patch.object(foundation, "check_locks"), \
             patch.object(foundation.tempfile, "TemporaryDirectory", side_effect=nested_temporary_directory), \
             patch.object(foundation, "sha256_file", return_value=foundation.DENO_SHA256), \
             patch.object(Path, "is_file", return_value=True), patch.object(Path, "is_dir", return_value=True), \
             patch.object(foundation, "copy_jose_cache"), \
             patch.object(foundation, "user_temp_is_safe", return_value=True), \
             patch.object(foundation, "probe", side_effect=lambda command, **kw: (
                 "/private/var/folders/ab/synthetic/T" if command[0] == "/usr/bin/getconf" else
                 "Xcode 27.2\nBuild version 27B52" if command[-1] == "-version" else
                 "Apple Swift version 6.4.2" if command[0].endswith("/swift") else "deno 2.9.8 (stable)")), \
             patch.object(foundation, "package_has_no_dependencies", return_value=False), \
             patch.object(foundation, "run_suite") as suite, contextlib.redirect_stderr(io.StringIO()):
            status = foundation.main(["--developer-dir", "/synthetic", "--deno", "/synthetic/deno",
                                      "--deno-cache", "/synthetic/cache"])
        self.assertEqual(status, 2)
        suite.assert_not_called()

    def test_wrong_swift_patch_version_is_rejected_before_tests(self):
        def version_probe(command, **kwargs):
            if command[0] == "/usr/bin/getconf":
                return "/private/var/folders/ab/synthetic/T"
            if command[-1] == "-version":
                return "Xcode 27.2\nBuild version 27B52"
            if command[0].endswith("/swift"):
                return "Apple Swift version 6.4.20"
            return "deno 2.9.8 (stable)"

        with patch.object(foundation, "check_locks"), \
             patch.object(foundation.tempfile, "TemporaryDirectory", side_effect=nested_temporary_directory), \
             patch.object(foundation, "sha256_file", return_value=foundation.DENO_SHA256), \
             patch.object(Path, "is_file", return_value=True), patch.object(Path, "is_dir", return_value=True), \
             patch.object(foundation, "copy_jose_cache"), \
             patch.object(foundation, "user_temp_is_safe", return_value=True), \
             patch.object(foundation, "probe", side_effect=version_probe), \
             patch.object(foundation, "run_suite") as suite, contextlib.redirect_stderr(io.StringIO()):
            status = foundation.main(["--developer-dir", "/synthetic", "--deno", "/synthetic/deno",
                                      "--deno-cache", "/synthetic/cache"])
        self.assertEqual(status, 2)
        suite.assert_not_called()

    def test_empty_cached_dependency_fails_before_suites(self):
        def version_probe(command, **kwargs):
            if command[0] == "/usr/bin/getconf":
                return "/private/var/folders/ab/synthetic/T"
            if len(command) > 1 and command[1] == "check":
                self.assertIn("--cached-only", command)
                raise foundation.PrerequisiteError("synthetic missing dependency")
            if command[-1] == "-version":
                return "Xcode 27.2\nBuild version 27B52"
            if command[0].endswith("/swift"):
                return "Apple Swift version 6.4.2"
            return "deno 2.9.8 (stable)"

        stderr = io.StringIO()
        with patch.object(foundation, "check_locks"), \
             patch.object(foundation.tempfile, "TemporaryDirectory", side_effect=nested_temporary_directory), \
             patch.object(foundation, "sha256_file", return_value=foundation.DENO_SHA256), \
             patch.object(Path, "is_file", return_value=True), patch.object(Path, "is_dir", return_value=True), \
             patch.object(foundation, "copy_jose_cache"), \
             patch.object(foundation, "user_temp_is_safe", return_value=True), \
             patch.object(foundation, "probe", side_effect=version_probe), \
             patch.object(foundation, "run_suite") as suite, contextlib.redirect_stderr(stderr):
            status = foundation.main(["--developer-dir", "/synthetic", "--deno", "/synthetic/deno",
                                      "--deno-cache", "/synthetic/empty-cache"])
        self.assertEqual(status, 2)
        self.assertIn("JOSE dependency is unavailable", stderr.getvalue())
        suite.assert_not_called()

    def test_all_child_tools_receive_os_network_denial(self):
        command = ["/synthetic/tool", "test"]
        scratch = "/private/tmp/weight-loss-foundation-test123"
        offline = foundation.offline_command(command, scratch)
        self.assertEqual(offline[:2], [foundation.SANDBOX_EXEC, "-p"])
        self.assertEqual(offline[3:], command)
        self.assertIn("(deny network*)", offline[2])
        self.assertIn("(deny file-write*)", offline[2])
        self.assertIn(scratch, offline[2])
        network_only = foundation.offline_command(command, scratch, restrict_writes=False)
        self.assertIn("(deny network*)", network_only[2])
        self.assertNotIn("file-write", network_only[2])
        with self.assertRaises(foundation.PrerequisiteError):
            foundation.offline_command(command, '/private/tmp/not-safe") (allow network*)')
        fake = unittest.mock.Mock(returncode=0, stdout="ok")
        with patch.object(foundation.subprocess, "run", return_value=fake) as run:
            self.assertEqual(foundation.probe(command, env={"TMPDIR": scratch}, cwd=ROOT), "ok")
            self.assertEqual(run.call_args.args[0], offline)
            self.assertTrue(foundation.run_suite("synthetic", command, env={"TMPDIR": scratch}, cwd=ROOT))
            self.assertEqual(run.call_args.args[0], offline)

    def test_cache_is_copied_without_modifying_original_and_symlinks_rejected(self):
        with tempfile.TemporaryDirectory(prefix="foundation-cache-copy-") as directory:
            root = Path(directory)
            package = root / "source/npm/registry.npmjs.org/jose/6.2.18"
            package.mkdir(parents=True)
            source = package / "index.js"
            source.write_text("export default 1;\n")
            destination = root / "scratch"
            digest = hashlib.sha256(b"index.js\0" + hashlib.sha256(source.read_bytes()).digest()).hexdigest()
            with patch.object(foundation, "JOSE_TREE_SHA256", digest), patch.object(foundation, "JOSE_FILE_COUNT", 1):
                foundation.copy_jose_cache(root / "source", destination)
                copied = destination / "npm/registry.npmjs.org/jose/6.2.18/index.js"
                self.assertEqual(copied.read_text(), source.read_text())
                copied.write_text("changed")
                self.assertEqual(source.read_text(), "export default 1;\n")
                source.write_text("tampered")
                with self.assertRaisesRegex(foundation.PrerequisiteError, "does not match"):
                    foundation.copy_jose_cache(root / "source", root / "tampered")
                (package / "link").symlink_to(source)
                with self.assertRaisesRegex(foundation.PrerequisiteError, "unsupported file"):
                    foundation.copy_jose_cache(root / "source", root / "other")


if __name__ == "__main__":
    unittest.main()
