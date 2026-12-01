"""Exercise the Swift evidence adapter against a copy of the archived campaign."""

import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

REPOSITORY = Path(__file__).resolve().parents[2]
ARCHIVE = Path("evidence/P0-05-swift-mutation-repair")
SOURCE_FREEZE = ARCHIVE / "quality136-qualification/source-freeze.json"
RUN = "full-quality136"

sys.path.insert(0, str(REPOSITORY / "scripts"))
from phase_gate import check_swift


class SwiftHostEvidenceAdapterTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name) / "checkout"
        archive = self.root / ARCHIVE
        archive.mkdir(parents=True)
        for original in (REPOSITORY / ARCHIVE).glob(f"{RUN}.*"):
            destination = archive / original.name
            if original.is_dir():
                shutil.copytree(original, destination)
            else:
                shutil.copy2(original, destination)
        shutil.copytree(
            REPOSITORY / SOURCE_FREEZE.parent,
            self.root / SOURCE_FREEZE.parent,
        )
        self.freeze = self.read_json(self.root / SOURCE_FREEZE)
        for category in (
            "compiled_model_persistence_source_sha256",
            "compiled_cli_check_input_sha256",
            "package_wrapper_sha256",
        ):
            for name in self.freeze[category]:
                destination = self.root / name
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(REPOSITORY / name, destination)

    @staticmethod
    def read_json(path):
        return json.loads(path.read_bytes())

    def run_adapter(self, output):
        return subprocess.run(
            [
                sys.executable,
                str(REPOSITORY / "scripts/adapt_swift_host_evidence.py"),
                "--root",
                str(self.root),
                "--output",
                str(output),
            ],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )

    def assert_rejects_alteration(self, relative_path, message):
        path = self.root / relative_path
        original = path.read_bytes()
        try:
            path.write_bytes(original + b"\n")
            output = self.root.parent / "rejected"
            result = self.run_adapter(output)
            self.assertEqual(result.returncode, 1, result)
            self.assertIn(message, result.stderr)
            self.assertFalse((output / "swift-report.json").exists())
        finally:
            path.write_bytes(original)

    def test_archived_campaign_normalizes_and_passes_swift_component_reader(self):
        output = self.root.parent / "accepted"
        result = self.run_adapter(output)
        self.assertEqual(result.returncode, 0, result.stderr)
        inventory_path = output / "swift-inventory.json"
        inventory = self.read_json(inventory_path)
        report = self.read_json(output / "swift-report.json")
        self.assertFalse(inventory["phase_scope_complete"])
        self.assertEqual(inventory["phase"], "P0")
        self.assertEqual(report["operator_set"], "swift-assertion-v1")
        self.assertEqual(
            set(inventory["sources"]),
            set(self.freeze["compiled_model_persistence_source_sha256"]),
        )
        self.assertEqual(len(inventory["sources"]), 5)
        self.assertEqual(set(inventory["tests"]), set(self.freeze["compiled_cli_check_input_sha256"]))
        self.assertFalse(any("/NavigationUI/" in name or "/NativeUITests/" in name
                             for name in inventory["sources"] + inventory["tests"]))
        archived_scope = self.read_json(self.root / ARCHIVE / f"{RUN}.scope.json")
        self.assertEqual({row["id"] for row in report["results"]}, set(archived_scope["expected_ids"]))
        self.assertEqual(len(report["results"]), 136)
        self.assertEqual({row["state"] for row in report["results"]}, {"assertion_killed"})
        self.assertEqual(report["plan_sha256"], hashlib.sha256(inventory_path.read_bytes()).hexdigest())
        self.assertEqual(check_swift(self.root, inventory, report, inventory_path), [])

    def test_same_archived_inputs_produce_identical_json_bytes(self):
        first = self.root.parent / "first"
        second = self.root.parent / "second"
        for output in (first, second):
            result = self.run_adapter(output)
            self.assertEqual(result.returncode, 0, result.stderr)
        for name in ("swift-inventory.json", "swift-report.json"):
            with self.subTest(name=name):
                self.assertEqual((first / name).read_bytes(), (second / name).read_bytes())

    def test_changed_source_harness_and_package_are_rejected(self):
        for category in (
            "compiled_model_persistence_source_sha256",
            "compiled_cli_check_input_sha256",
            "package_wrapper_sha256",
        ):
            relative_path = next(iter(self.freeze[category]))
            with self.subTest(path=relative_path):
                self.assert_rejects_alteration(relative_path, "evidence digest differs")

    def test_modified_strict_raw_log_and_receipt_are_rejected(self):
        paths = (
            ARCHIVE / f"{RUN}.strict.json",
            ARCHIVE / f"{RUN}.raw.json",
            next((self.root / ARCHIVE / f"{RUN}.logs").glob("*.log")).relative_to(self.root),
            next((self.root / ARCHIVE / f"{RUN}.receipts").glob("*.json")).relative_to(self.root),
        )
        for path in paths:
            with self.subTest(path=path):
                self.assert_rejects_alteration(path, "evidence digest differs")

    def test_modified_before_or_after_baseline_is_rejected(self):
        for stage in ("before", "after"):
            with self.subTest(stage=stage):
                self.assert_rejects_alteration(
                    ARCHIVE / f"{RUN}.{stage}-baseline.txt", "evidence digest differs"
                )

    def test_independently_pinned_review_and_freeze_cannot_be_replaced(self):
        for path in (ARCHIVE / f"{RUN}.independent-root-review.json", SOURCE_FREEZE):
            with self.subTest(path=path):
                self.assert_rejects_alteration(path, "evidence digest differs")

    def test_swift_reader_rechecks_normalized_archive_inputs(self):
        output = self.root.parent / "approved-at-capture"
        result = self.run_adapter(output)
        self.assertEqual(result.returncode, 0, result.stderr)
        inventory_path = output / "swift-inventory.json"
        inventory = self.read_json(inventory_path)
        report = self.read_json(output / "swift-report.json")
        raw = self.root / ARCHIVE / f"{RUN}.raw.json"
        raw.write_bytes(raw.read_bytes() + b"\n")
        self.assertIn(
            "Swift inventory discovery inputs changed",
            check_swift(self.root, inventory, report, inventory_path),
        )


if __name__ == "__main__":
    unittest.main()
