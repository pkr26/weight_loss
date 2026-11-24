"""P0-04 resource acceptance checks, not runtime/clinical verification.

These check the committed preparation artifact and its canonical traceability.
There is no clinical evaluator or approval loader to exercise in this package.
"""

from __future__ import annotations

import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


def read(relative: str) -> dict:
    return json.loads((ROOT / relative).read_text())


class PreparationResourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.availability = read("Resources/Clinical/availability.preparation.v1.json")
        cls.dossiers = read("Resources/Clinical/review-dossiers.preparation.v1.json")["dossiers"]
        cls.inventory = read("Resources/Content/inventory.preparation.v1.json")
        cls.template = read("Resources/Clinical/approval-evidence.template.v1.json")
        cls.backlog = read("docs/backlog.json")

    def test_every_json_preparation_resource_parses(self) -> None:
        files = sorted((ROOT / "Resources").rglob("*.json"))
        self.assertEqual(len(files), 4)
        for path in files:
            with self.subTest(path=path.name):
                self.assertEqual(json.loads(path.read_text())["preparation_format_version"], 1)

    def test_no_resource_implies_a_runtime_approval(self) -> None:
        self.assertEqual(self.availability["status"], "preparation_only_not_runtime_policy")
        self.assertEqual(self.availability["approval_status"], "unreviewed")
        self.assertIsNone(self.availability["approval"])
        self.assertEqual(self.availability["eligibility_default"], "unknownIncomplete")
        for key in ("clinical_policy_version", "clinical_rules", "target_formulas", "estimate_models"):
            self.assertIsNone(self.availability[key], key)

    def test_all_required_decision_gates_stay_unresolved(self) -> None:
        gates = self.availability["decision_gates"]
        self.assertEqual(set(gates), {"O002", "O003", "O004", "O009", "O015"})
        for ident, gate in gates.items():
            with self.subTest(decision=ident):
                self.assertEqual(gate["state"], "unresolved")
                self.assertTrue(gate["blocks"])
                self.assertEqual(len(gate["blocks"]), len(set(gate["blocks"])))
        self.assertIn("realUserMedicationTracking", gates["O015"]["blocks"])
        self.assertIn("fastingReminderEligibility", gates["O002"]["blocks"])
        self.assertIn("personalizedMetabolicEstimate", gates["O004"]["blocks"])

    def test_unavailable_result_has_no_fabricated_value(self) -> None:
        result = self.availability["unavailable_result"]
        self.assertEqual(result["kind"], "unavailable")
        self.assertEqual(result["reason_code"], "qualified_review_required")
        for field in ("model_version", "estimated_value", "uncertainty"):
            self.assertIsNone(result[field])

    def test_stopping_and_non_fasting_recovery_are_not_approval_gated(self) -> None:
        invariants = self.availability["recovery_invariants"]
        self.assertIn("endingExistingFastNeverRequiresClinicalApproval", invariants)
        self.assertIn("nonFastingManualToolsRemainAvailable", invariants)
        self.assertIn("unknownIsNotEligible", invariants)
        self.assertIn("noNumericFallback", invariants)
        self.assertIn("unavailableDoesNotCompleteParity", invariants)
        self.assertIn("noAutomaticConsent", invariants)

    def test_each_clinical_decision_has_a_review_dossier(self) -> None:
        decisions = [item["decision_id"] for item in self.dossiers]
        self.assertEqual(set(decisions), {"O002", "O003", "O004", "O015"})
        self.assertEqual(len(decisions), len(set(decisions)))
        for item in self.dossiers:
            with self.subTest(decision=item["decision_id"]):
                self.assertEqual(item["status"], "candidate_review_dossier")
                self.assertIn("CLINICAL", item["owner_roles"])
                self.assertTrue(item["candidate_review_inputs"])
                self.assertTrue(item["review_questions"])
                self.assertGreaterEqual(len(item["required_evidence"]), 6)
                self.assertTrue(item["unavailable_behavior"])

    def test_no_dossier_claims_review_or_contains_a_formula(self) -> None:
        for item in self.dossiers:
            with self.subTest(decision=item["decision_id"]):
                self.assertIsNone(item["approval"])
                self.assertIsNone(item["approved_policy"])
                self.assertIsNone(item["clinical_rules"])
                self.assertIsNone(item["formula"])
                self.assertEqual(item["qualified_reviewers"], [])
                self.assertEqual(item["signed_evidence"], [])

    def test_model_feasibility_is_undetermined_for_both_estimate_gates(self) -> None:
        for item in self.dossiers:
            if item["decision_id"] not in {"O004", "O015"}:
                continue
            with self.subTest(decision=item["decision_id"]):
                feasibility = item["feasibility"]
                self.assertEqual(feasibility["state"], "undetermined")
                self.assertIsNone(feasibility["formula"])
                self.assertGreaterEqual(len(feasibility["possible_dispositions"]), 2)
                self.assertIn("No ", feasibility["assessment"])

    def test_dossier_packages_and_qa_cases_exist_in_canonical_registry(self) -> None:
        packages = {item["id"] for item in self.backlog["work_packages"]}
        cases = {item["id"] for item in self.backlog["verification_registry"]["qa_cases"]}
        for item in self.dossiers:
            with self.subTest(decision=item["decision_id"]):
                self.assertTrue(set(item["downstream_packages"]) <= packages)
                self.assertTrue(set(item["qa_case_ids"]) <= cases)

    def test_approval_template_cannot_be_mistaken_for_signed_evidence(self) -> None:
        self.assertEqual(self.template["state"], "template_not_approval")
        for key in ("decision_id", "artifact_id", "artifact_version", "artifact_sha256",
                    "review_result", "reviewed_at", "review_due_at", "signed_source_evidence_path"):
            self.assertIsNone(self.template[key], key)
        self.assertTrue(all(value is None for value in self.template["reviewer"].values()))
        self.assertEqual(self.template["validation_report_paths"], [])
        self.assertIn("No loader", self.template["implementation_note"])

    def test_inventory_is_original_plan_and_not_published_content(self) -> None:
        self.assertEqual(self.inventory["status"], "original_editorial_plan_only")
        self.assertIs(self.inventory["publication_approved"], False)
        self.assertIs(self.inventory["qualified_review_completed"], False)
        self.assertEqual(len(self.inventory["items"]), 12)
        identifiers = [item["content_id"] for item in self.inventory["items"]]
        self.assertEqual(len(identifiers), len(set(identifiers)))
        self.assertEqual({item["media_type"] for item in self.inventory["items"]},
                         {"article", "audio", "video"})

    def test_every_inventory_item_has_explicit_work_remaining(self) -> None:
        for item in self.inventory["items"]:
            with self.subTest(content=item["content_id"]):
                self.assertEqual(item["status"], "outline_only_unpublished")
                self.assertIs(item["published"], False)
                self.assertIsNone(item["assigned_author"])
                self.assertIsNone(item["qualified_clinical_reviewer"])
                self.assertIsNone(item["reviewed_at"])
                self.assertIsNone(item["review_due_at"])
                self.assertIsNone(item["approval"])
                self.assertEqual(item["sources"], [])
                self.assertEqual(item["rights_status"], "no_external_assets_selected")
                for field in ("media_asset", "transcript_asset", "caption_asset",
                              "audio_description_asset", "download_permission"):
                    self.assertIsNone(item[field], field)
                self.assertIn("O009", item["requires_decisions"])

    def test_content_review_accessibility_maintenance_are_required(self) -> None:
        for item in self.inventory["items"]:
            with self.subTest(content=item["content_id"]):
                self.assertEqual(item["owner_role"], "CONTENT")
                self.assertIn("qualifiedClinicalReview", item["review_workflow"])
                self.assertIn("accessibilityAndEditorialQA", item["review_workflow"])
                self.assertGreaterEqual(len(item["required_accessibility"]), 4)
                self.assertIn("rightsWithdrawal", item["maintenance"]["review_trigger"])
                self.assertTrue(item["maintenance"]["retirement"])
                if "medication" in item["content_id"]:
                    self.assertIn("O015", item["requires_decisions"])

    def test_inventory_traceability_uses_existing_requirement_and_roadmap_ids(self) -> None:
        requirements = {item["id"] for item in self.backlog["requirements"]}
        roadmap = {item["id"] for item in self.backlog["product_roadmap"]["items"]}
        for item in self.inventory["items"]:
            trace = item["traceability"]
            with self.subTest(content=item["content_id"]):
                self.assertTrue(trace["requirement_ids"])
                self.assertTrue(set(trace["requirement_ids"]) <= requirements)
                self.assertTrue(set(trace["roadmap_ids"]) <= roadmap)


if __name__ == "__main__":
    unittest.main()
