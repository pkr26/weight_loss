"""Checks for negative source observations absent from the captured packet."""
from pathlib import Path
import runpy
import unittest


verify_package = runpy.run_path(Path(__file__).with_name("verify-upstream.py"))["verify_package"]


class SourceObservationTests(unittest.TestCase):
    def setUp(self):
        repository = "https://github.com/example/source"
        revision = "a" * 40
        self.publisher = {"git": {"sha1": revision}}
        self.package = {"name": "fixture", "version": "1.0.0", "repository": repository,
                        "archive_sha256": "b" * 64, "license_expression": "MIT",
                        "packaged_vcs_info": {"publisher_fields": self.publisher}}
        self.row = {"group": f"github/example/source/{revision}", "method": "packaged_vcs",
                    "publisher_repository": repository, "publisher_path": None,
                    "cargo_archive_sha256": self.package["archive_sha256"],
                    "published_license_expression": "MIT", "searched_tree_paths": [""],
                    "unproven_tree_paths": [], "notice_paths": []}
        self.group = {"file_observations": {}}
        self.trees = {"": {}}

    def inspect(self):
        collector = {"is_named_notice": lambda path: path == "LICENSE"}
        return verify_package("fixture-1.0.0", self.package, self.row, self.group,
                              self.trees, {}, {}, collector, None)

    def test_retains_named_notice_with_unavailable_bytes(self):
        blob = "c" * 40
        self.trees[""]["LICENSE"] = (0o100644, blob)
        self.group["file_observations"]["LICENSE"] = {"git_blob": blob, "http_status": 404}
        self.row["disposition"] = "candidate_bytes_unavailable"
        report = self.inspect()
        self.assertEqual(report["disposition"], "candidate_bytes_unavailable")
        self.assertEqual(report["notice_candidates"], [])
        self.assertEqual(report["unavailable_notice_bytes"], [
            {"path": "LICENSE", "http_status": 404, "git_blob": blob},
        ])

    def test_requires_manifest_at_recorded_publisher_path(self):
        self.publisher["path_in_vcs"] = "published/path"
        self.trees["other"] = {}
        self.row.update(publisher_path="published/path", manifest_path="other/Cargo.toml",
                        searched_tree_paths=["", "other"])
        with self.assertRaisesRegex(ValueError, "Source manifest leaves the published path"):
            self.inspect()

    def test_checks_publisher_path_even_when_source_unavailable(self):
        self.publisher["path_in_vcs"] = "published/path"
        self.row["disposition"] = "source_tree_unavailable"
        self.trees = {}
        with self.assertRaisesRegex(ValueError, "detached from the archived package"):
            self.inspect()

    def test_retains_checked_and_unproven_ancestors(self):
        self.publisher["path_in_vcs"] = "package/subdirectory"
        self.trees["package"] = {}
        self.row.update(publisher_path="package/subdirectory", searched_tree_paths=["", "package"],
                        unproven_tree_paths=["package/subdirectory"], disposition="no_candidate_in_checked_trees")
        report = self.inspect()
        self.assertEqual(report["searched_tree_paths"], ["", "package"])
        self.assertEqual(report["unproven_tree_paths"], ["package/subdirectory"])


if __name__ == "__main__":
    unittest.main()
