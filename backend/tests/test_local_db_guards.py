"""Offline checks of the task-only bootstrap's early fail-closed guards."""

from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import importlib.util
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location("local_backend", Path(__file__).resolve().parents[1] / "scripts/local_backend.py")
local_backend = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(local_backend)

BACKEND = Path(__file__).resolve().parents[1]


class BootstrapGuardTests(unittest.TestCase):
    def test_changed_config_is_rejected_before_engine_access(self):
        with tempfile.TemporaryDirectory(prefix="wlp1-guard-test-") as directory:
            root = Path(directory)
            (root / "scripts").mkdir()
            (root / "supabase").mkdir()
            shutil.copy(BACKEND / "scripts/local-db.sh", root / "scripts/local-db.sh")
            shutil.copy(BACKEND / "scripts/local_backend.py", root / "scripts/local_backend.py")
            config = root / "supabase/config.toml"
            shutil.copy(BACKEND / "supabase/config.toml", config)
            with config.open("a") as destination:
                destination.write("\n# altered synthetic config\n")
            result = subprocess.run(
                [str(root / "scripts/local-db.sh"), "start"],
                capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("does not match its pin", result.stderr)
            self.assertNotIn("altered synthetic config", result.stderr)

    def test_linked_project_is_rejected_before_engine_access(self):
        with tempfile.TemporaryDirectory(prefix="wlp1-guard-test-") as directory:
            root = Path(directory)
            (root / "scripts").mkdir()
            (root / "supabase/.temp").mkdir(parents=True)
            shutil.copy(BACKEND / "scripts/local-db.sh", root / "scripts/local-db.sh")
            shutil.copy(BACKEND / "scripts/local_backend.py", root / "scripts/local_backend.py")
            shutil.copy(BACKEND / "supabase/config.toml", root / "supabase/config.toml")
            (root / "supabase/.temp/project-ref").write_text("synthetic-linked-project")
            result = subprocess.run(
                [str(root / "scripts/local-db.sh"), "start"],
                capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Linked remote projects are not permitted", result.stderr)
            self.assertNotIn("synthetic-linked-project", result.stderr)
            (root / "supabase/.temp/project-ref").unlink()
            (root / "supabase/.temp/project-ref").symlink_to("missing-synthetic-target")
            symlink_result = subprocess.run(
                [str(root / "scripts/local-db.sh"), "start"],
                capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(symlink_result.returncode, 0)
            self.assertIn("Linked remote projects are not permitted", symlink_result.stderr)


class OwnershipGuardTests(unittest.TestCase):
    def private_root(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name) / "task"
        root.mkdir(mode=0o700)
        (root / "home").mkdir(mode=0o700)
        return root

    def test_foreign_same_named_profile_is_not_started_or_claimed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            profile = root / "home/.colima/wlp1final"
            profile.mkdir(parents=True)
            calls = []
            guard = local_backend.Guard(root=root / "task", home=root / "home", runner=lambda *args: calls.append(args))
            with patch.object(guard, "pins"):
                with self.assertRaisesRegex(local_backend.Refused, "profile already exists"):
                    guard.create()
            self.assertEqual(calls, [])
            self.assertFalse((root / "task").exists())

    def test_foreign_named_engine_is_rejected_before_mutation(self):
        calls = []
        def runner(argv, env):
            calls.append(argv[1:])
            self.assertNotIn("DOCKER_CONTEXT", env)
            return '{"Name":"colima-wlp1final","ServerVersion":"29.5.2","ID":"foreign-engine"}'
        guard = local_backend.Guard(root=self.private_root(), runner=runner)
        marker = {"engine": "owned-engine", "volume": None, "container": None, "networks": {}, "network": None}
        with patch.object(guard, "lima", return_value={"status": "Running"}), patch.object(guard, "select_socket", side_effect=lambda: setattr(guard, "socket", Path("/synthetic/test.sock"))):
            with self.assertRaisesRegex(local_backend.Refused, "engine identity changed"):
                guard.verify(marker)
        self.assertEqual(calls, [["info", "--format", "{{json .}}"]])

    def test_unrecorded_conflicting_volume_is_rejected_without_mutation(self):
        calls = []
        def runner(argv, env):
            args = argv[1:]
            calls.append(args)
            if args[0] == "info":
                return '{"Name":"colima-wlp1final","ServerVersion":"29.5.2","ID":"owned-engine"}'
            if args[:2] == ["volume", "ls"]:
                return "foreign-volume\n"
            self.fail("Unexpected command: " + repr(args))
        guard = local_backend.Guard(root=self.private_root(), runner=runner)
        marker = {"engine": "owned-engine", "volume": None, "container": None, "networks": {}, "network": None}
        with patch.object(guard, "lima", return_value={"status": "Running"}), patch.object(guard, "select_socket", side_effect=lambda: setattr(guard, "socket", Path("/synthetic/test.sock"))):
            with self.assertRaisesRegex(local_backend.Refused, "Unexpected task volume"):
                guard.verify(marker)
        self.assertEqual([c[0] for c in calls], ["info", "volume"])

    def test_same_named_unrecorded_volume_is_not_adopted(self):
        guard = local_backend.Guard()
        marker = {"engine": "owned-engine", "volume": None, "container": None, "networks": {}, "network": None}
        foreign = {"Name": local_backend.CONTAINER, "Driver": "local", "CreatedAt": "foreign"}
        with patch.object(guard, "lima", return_value={"status": "Running"}), patch.object(guard, "select_socket"), patch.object(guard, "engine", return_value="owned-engine"), patch.object(guard, "volume", return_value=foreign), patch.object(guard, "containers") as containers:
            with self.assertRaisesRegex(local_backend.Refused, "volume identity mismatch"):
                guard.verify(marker)
            containers.assert_not_called()

    def test_failed_creation_leaves_no_marker_or_automatic_cleanup(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            guard = local_backend.Guard(root=root / "task", home=root / "home")
            with patch.object(guard, "pins"), patch.object(guard, "command", side_effect=local_backend.Refused("synthetic crash")):
                with self.assertRaisesRegex(local_backend.Refused, "synthetic crash"):
                    guard.create()
            self.assertTrue((root / "task").is_dir())
            self.assertFalse((root / "task/owner.json").exists())
            import os
            os.close(guard.lock_fd)

    def test_missing_previously_recorded_volume_is_rejected(self):
        guard = local_backend.Guard()
        marker = {"engine": "owned-engine", "volume": {"Name": local_backend.CONTAINER}, "container": None, "networks": {}, "network": None}
        with patch.object(guard, "lima", return_value={"status": "Running"}), patch.object(guard, "select_socket"), patch.object(guard, "engine", return_value="owned-engine"), patch.object(guard, "volume", return_value=None), patch.object(guard, "containers") as containers:
            with self.assertRaisesRegex(local_backend.Refused, "volume identity mismatch"):
                guard.verify(marker)
            containers.assert_not_called()

    def test_symlinked_marker_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "task"
            root.mkdir(mode=0o700)
            (root / "owner.json").symlink_to("foreign-marker")
            guard = local_backend.Guard(root=root)
            with self.assertRaisesRegex(local_backend.Refused, "Unsafe task identity"):
                guard.load()

    def test_bridge_with_an_endpoint_is_rejected(self):
        guard = local_backend.Guard()
        bridge = {"Name": "bridge", "Driver": "bridge", "Scope": "local", "Containers": {"foreign": {}}, "Labels": {}, "Options": {"com.docker.network.bridge.default_bridge": "true"}}
        with patch.object(guard, "inspect", return_value=bridge):
            with self.assertRaisesRegex(local_backend.Refused, "Unexpected built-in bridge"):
                guard.bridge_shape()

    def test_bridge_wrong_driver_is_rejected(self):
        guard = local_backend.Guard()
        bridge = {"Name": "bridge", "Driver": "overlay", "Scope": "local", "Containers": {}, "Labels": {}, "Options": {"com.docker.network.bridge.default_bridge": "true"}}
        with patch.object(guard, "inspect", return_value=bridge):
            with self.assertRaisesRegex(local_backend.Refused, "Unexpected built-in bridge"):
                guard.bridge_shape()

    def test_docker_and_supabase_receive_private_home_only(self):
        root = self.private_root()
        home = root.parent / "real-home"
        calls = []
        def runner(argv, env):
            calls.append((argv, env))
            return ""
        guard = local_backend.Guard(root=root, home=home, runner=runner)
        guard.socket = root / "synthetic.sock"
        with patch.dict("os.environ", {"SUPABASE_ACCESS_TOKEN": "synthetic-secret", "DOCKER_CONTEXT": "foreign"}):
            guard.command("docker", "info", docker=True)
            guard.command("supabase", "status", docker=True)
            guard.command("limactl", "list")
            guard.command("colima", "status")
        for argv, env in calls[:3]:
            self.assertEqual(env["HOME"], str(root / "home"))
            self.assertNotIn("SUPABASE_ACCESS_TOKEN", env)
            self.assertNotIn("DOCKER_CONTEXT", env)
        self.assertEqual(calls[3][1]["HOME"], str(home))

    def test_symlinked_private_home_refuses_before_running_cli(self):
        root = self.private_root()
        (root / "home").rmdir()
        (root / "home").symlink_to(root.parent)
        calls = []
        guard = local_backend.Guard(root=root, runner=lambda *args: calls.append(args))
        with self.assertRaisesRegex(local_backend.Refused, "Unsafe task identity"):
            guard.command("supabase", "status")
        self.assertEqual(calls, [])

    def test_task_lock_refuses_overlapping_operations(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "task"
            root.mkdir(mode=0o700)
            first = local_backend.Guard(root=root)
            second = local_backend.Guard(root=root)
            first.lock()
            try:
                with self.assertRaisesRegex(local_backend.Refused, "Another task operation"):
                    second.lock()
            finally:
                import os
                os.close(first.lock_fd)

    def test_symlinked_task_root_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "actual"
            target.mkdir(mode=0o700)
            (root / "linked").symlink_to(target)
            guard = local_backend.Guard(root=root / "linked")
            with self.assertRaisesRegex(local_backend.Refused, "Unsafe task identity"):
                guard.lock()


if __name__ == "__main__":
    unittest.main()
