import json
from pathlib import Path
import runpy
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
build_report = runpy.run_path(str(ROOT / "scripts/report_release_evidence.py"))["build_report"]


class ReleaseEvidenceTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory(prefix="release-evidence-test-")
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.component = {"task_id": "paired", "state": "verified", "review_evidence": "evidence/review.json",
                          "test_evidence": "evidence/test.json"}
        self.write("docs/status.json", {"phase_gates": [{"phase_id": "P0", "state": "passed"},
                                                        {"phase_id": "P10", "state": "blocked"}]})
        self.write("evidence/review.json", {"reviewer": "review agent", "revision": "a" * 40, "verdict": "GREEN"})
        self.write("evidence/test.json", {"tester": "test agent", "revision": "a" * 40, "verdict": "GREEN"})

    def write(self, relative, value):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value))

    def report(self, *additional_components):
        self.write("docs/backlog.json", {
            "work_packages": [{"id": "P10-01", "component_reviews": [self.component, *additional_components]},
                              {"id": "P10-03", "state": "planned"}],
            "requirements": [{"priority": "must", "verification": {"state": "verified"}},
                             {"priority": "must", "verification": {"state": "not_started"}},
                             {"priority": "should", "verification": {"state": "not_started"}}],
        })
        return build_report(self.root)

    def test_matching_receipts_do_not_change_phase_or_device_status(self):
        report = self.report({"task_id": "written", "state": "verified", "review_evidence": "legacy.md"})
        self.assertEqual(report["phase_acceptance_pending"], ["P10"])
        self.assertEqual(report["mandatory_requirements"], {"total": 2, "verified": 1})
        self.assertEqual(report["physical_device_verification"], {"package": "P10-03", "state": "planned"})
        self.assertEqual(report["component_receipts"], {
            "matched": 1, "manual_review": 1, "inconsistencies": [],
            "manual_components": [{"package": "P10-01", "component": "written"}],
        })

    def test_inconsistent_revision_verdict_and_actor_are_reported(self):
        candidates = [
            {"tester": "test agent", "revision": "b" * 40, "verdict": "GREEN"},
            {"tester": "test agent", "revision": "a" * 40, "verdict": "RED"},
            {"tester": " review agent ", "revision": "a" * 40, "verdict": "GREEN"},
        ]
        for receipt in candidates:
            with self.subTest(receipt=receipt):
                self.write("evidence/test.json", receipt)
                result = self.report()["component_receipts"]
                self.assertEqual(result["matched"], 0)
                self.assertEqual(result["manual_review"], 0)
                self.assertEqual(len(result["inconsistencies"]), 1)
                self.assertEqual(result["inconsistencies"][0]["component"], "paired")

    def test_out_of_repository_receipt_is_refused(self):
        self.component["test_evidence"] = "../outside.json"
        result = self.report()["component_receipts"]
        self.assertEqual(result["matched"], 0)
        self.assertEqual(result["inconsistencies"][0]["reason"], "Receipt path leaves the repository.")

    def test_incomplete_structured_pair_is_an_error_but_legacy_pair_is_manual(self):
        self.write("evidence/test.json", {"tester": "test agent", "revision": "a" * 40})
        result = self.report()["component_receipts"]
        self.assertEqual(result["manual_review"], 0)
        self.assertEqual(result["inconsistencies"][0]["reason"], "Structured review and test receipts are incomplete.")
        self.write("evidence/test.json", ["invalid structured test"])
        self.assertEqual(len(self.report()["component_receipts"]["inconsistencies"]), 1)

        self.write("evidence/review.json", {"check": "legacy review"})
        self.write("evidence/test.json", {"check": "legacy test"})
        result = self.report()["component_receipts"]
        self.assertEqual(result["manual_review"], 1)
        self.assertEqual(result["inconsistencies"], [])

    def test_duplicate_decoded_members_cannot_override_a_verdict(self):
        exact_revision = "a" * 40
        (self.root / "evidence/review.json").write_text(
            '{"reviewer":"review agent","verdict":"RED","ver\\u0064ict":"GREEN","revision":"' + exact_revision + '"}'
        )
        result = self.report()["component_receipts"]
        self.assertEqual(result["matched"], 0)
        self.assertEqual(result["inconsistencies"][0]["reason"], "Duplicate JSON member.")
