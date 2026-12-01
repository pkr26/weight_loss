"""Regression tests for planning evidence, roadmap scope and release barriers.

Each test mutates an isolated copy of the actual planning documents. These tests
exercise the validator executable; they do not build or test the iOS application.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from cli_subject import CLIEntrypointChecks, load_cli_subject


PROJECT = Path(__file__).resolve().parents[2]


class PlanningValidatorEntrypointTests(CLIEntrypointChecks, unittest.TestCase):
    module_name = "validate_plan"


class PlanningValidatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.snapshot_directory = tempfile.TemporaryDirectory(prefix="plan-validator-baseline-")
        cls.snapshot = Path(cls.snapshot_directory.name) / "project"
        shutil.copytree(PROJECT, cls.snapshot,
                        ignore=shutil.ignore_patterns(".git", "__pycache__", ".DS_Store",
                                                     ".build", ".venv", "node_modules"))

    @classmethod
    def tearDownClass(cls) -> None:
        cls.snapshot_directory.cleanup()

    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory(prefix="plan-validator-case-")
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name) / "project"
        if sys.platform == "darwin":
            # APFS clones keep per-case writes isolated without recopying every artifact.
            subprocess.run(["/bin/cp", "-cR", self.snapshot, self.root], check=True)
        else:
            shutil.copytree(self.snapshot, self.root)
        self.backlog_path = self.root / "docs/backlog.json"
        self.backlog = json.loads(self.backlog_path.read_text())

    def run_validator(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        self.backlog_path.write_text(json.dumps(self.backlog, indent=2) + "\n")
        return subprocess.run([sys.executable, str(self.root / "scripts/validate_plan.py"), *arguments],
                              cwd=self.root, text=True, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, check=False, timeout=30)

    def assert_rejected(self, message: str) -> None:
        result = self.run_validator()
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn(message, result.stdout)
        self.assertNotIn("Traceback", result.stdout)

    def package_without_dependencies(self) -> dict:
        return next(work for work in self.backlog["work_packages"]
                    if not work["depends_on"] and work["id"] == "P0-02")

    def roadmap_item(self, classification: str = "existing_scope_upgrade") -> dict:
        return next(item for item in self.backlog["product_roadmap"]["items"]
                    if item["classification"] == classification)

    def write_status(self, status: dict) -> None:
        (self.root / "docs/status.json").write_text(json.dumps(status, indent=2) + "\n")

    def synthetic_completion(self, include_optional: bool = False) -> None:
        """Construct isolated structural fixtures; this is never actual app evidence."""
        evidence = self.root / "evidence/validator-fixture/structural-only.txt"
        evidence.parent.mkdir(parents=True, exist_ok=True)
        evidence.write_text("Synthetic validator fixture only; no runtime or qualified approval.\n")
        handoff = self.root / "docs/handoffs/validator-fixture.md"
        handoff.write_text("Synthetic structural test handoff; no product completion.\n")
        for work in self.backlog["work_packages"]:
            if work["mandatory"] or include_optional:
                work.update(state="verified",
                            evidence=["evidence/validator-fixture/structural-only.txt"],
                            handoff="docs/handoffs/validator-fixture.md")

    def verified_requirement(self, requirement_id: str, qa_state: str) -> tuple[dict, str]:
        self.synthetic_completion()
        requirement = next(item for item in self.backlog["requirements"]
                           if item["id"] == requirement_id)
        case_id = requirement["qa_case_ids"][0]
        requirement["qa_case_ids"] = [case_id]
        requirement["verification"].update(
            state="verified", evidence=["evidence/validator-fixture/structural-only.txt"])
        entry = next(item for item in self.backlog["verification_registry"]["qa_cases"]
                     if item["id"] == case_id)
        entry.update(state=qa_state, evidence=["evidence/validator-fixture/structural-only.txt"],
                     applicability="Synthetic optional-surface fixture", reason="Not enabled in fixture")
        status = json.loads((self.root / "docs/status.json").read_text())
        status["implementation_verified_requirements"] = 1
        self.write_status(status)
        return requirement, case_id

    def test_current_documentation_baseline_passes(self) -> None:
        result = self.run_validator()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("PASS: implementation playbook structure", result.stdout)
        self.assertIn("This validates planning structure only", result.stdout)

    def test_legacy_production_ownership_roots_fail(self) -> None:
        work = self.package_without_dependencies()
        for path in ("Apps/iOS/", "Packages/ProductCore/Sources/Domain/",
                     "Backend/supabase/migrations/", "project.yml"):
            with self.subTest(path=path):
                work["owned_areas"] = [path]
                self.assert_rejected(f"P0-02 production ownership must use frontend/ or backend/: {path}")

    def test_nested_frontend_swiftpm_ownership_starts_at_sources_or_tests(self) -> None:
        work = self.package_without_dependencies()
        invalid = "frontend/Packages/ProductCore/FastingDomain/"
        work["owned_areas"] = [invalid]
        self.assert_rejected(f"P0-02 SwiftPM target path omits Sources/Tests: {invalid}")
        work["owned_areas"] = [
            "frontend/Packages/ProductCore/Sources/FastingDomain/",
            "frontend/Packages/ProductCore/Tests/FastingDomainTests/",
        ]
        result = self.run_validator()
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_workspace_readmes_are_checked_for_broken_links(self) -> None:
        broken = "../Contracts/missing-shared-contract.md"
        for relative in ("frontend/README.md", "backend/README.md"):
            with self.subTest(readme=relative):
                readme = self.root / relative
                original = readme.read_text()
                try:
                    readme.write_text(original + f"\n[Missing contract]({broken})\n")
                    self.assert_rejected(f"Broken local link in {relative}: {broken}")
                finally:
                    readme.write_text(original)

    def test_implemented_without_evidence_and_handoff_fails(self) -> None:
        work = self.package_without_dependencies()
        work.update(state="implemented", evidence=[], handoff=None)
        result = self.run_validator()
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn(f"{work['id']} claims completion without evidence", result.stdout)
        self.assertIn(f"{work['id']} implemented without a handoff", result.stdout)

    def test_implemented_with_missing_evidence_file_fails(self) -> None:
        work = self.package_without_dependencies()
        work.update(state="implemented", evidence=["evidence/does-not-exist.txt"],
                    handoff="docs/handoffs/P0-01-research-refresh.md")
        self.assert_rejected(f"{work['id']} missing evidence file")

    def test_implemented_with_missing_handoff_file_fails(self) -> None:
        work = self.package_without_dependencies()
        work.update(state="implemented", evidence=["evidence/planning/validation.txt"],
                    handoff="docs/handoffs/does-not-exist.md")
        self.assert_rejected(f"{work['id']} missing handoff file")

    def test_verified_documentation_with_missing_handoff_fails(self) -> None:
        work = next(work for work in self.backlog["work_packages"]
                    if work["id"] == "P0-01")
        work["handoff"] = "docs/handoffs/does-not-exist.md"
        self.assert_rejected("P0-01 missing handoff file")

    def test_unknown_roadmap_requirement_fails(self) -> None:
        self.roadmap_item()["existing_requirement_ids"].append("missing.requirement")
        self.assert_rejected("unknown roadmap requirement missing.requirement")

    def test_unknown_roadmap_package_fails(self) -> None:
        self.roadmap_item()["depends_on_work_packages"].append("P999-99")
        self.assert_rejected("unknown roadmap package P999-99")

    def test_unknown_roadmap_decision_fails(self) -> None:
        self.roadmap_item()["decision_ids"].append("O999")
        self.assert_rejected("unknown roadmap decision O999")

    def test_candidate_cannot_be_launch_mandatory(self) -> None:
        self.roadmap_item("candidate_extension")["launch_required"] = True
        self.assert_rejected("candidate extension cannot be launch mandatory")

    def test_existing_scope_cannot_silently_become_optional(self) -> None:
        self.roadmap_item()["launch_required"] = False
        self.assert_rejected("existing scope upgrade must preserve launch coverage")

    def test_roadmap_classification_must_be_known(self) -> None:
        self.roadmap_item()["classification"] = "implemented_feature"
        self.assert_rejected("invalid roadmap classification")

    def test_roadmap_cannot_claim_native_implementation(self) -> None:
        self.roadmap_item()["implementation_state"] = "verified"
        self.assert_rejected("roadmap metadata cannot claim implementation")

    def test_promotion_gate_cannot_be_blank(self) -> None:
        self.roadmap_item("candidate_extension")["promotion_gate"] = "  "
        self.assert_rejected("has no promotion gate")

    def test_acceptance_must_have_a_real_definition(self) -> None:
        item = self.roadmap_item()
        acceptance = item["acceptance_ids"][0]
        definition = self.root / self.backlog["product_roadmap"]["definition"]
        text = definition.read_text()
        text, count = re.subn(r"^\| " + re.escape(acceptance) + r" \|.*\n", "", text,
                             flags=re.MULTILINE)
        self.assertEqual(count, 1, "The baseline must contain one acceptance definition")
        definition.write_text(text)
        self.assert_rejected(f"acceptance definition missing: {acceptance}")

    def test_candidate_acceptance_cannot_expand_existing_requirement(self) -> None:
        upgrade = self.roadmap_item()
        requirement = next(req for req in self.backlog["requirements"]
                           if req["id"] == upgrade["existing_requirement_ids"][0])
        acceptance = self.roadmap_item("candidate_extension")["acceptance_ids"][0]
        requirement.setdefault("product_acceptance_ids", []).append(acceptance)
        self.assert_rejected("lacks matching existing-scope ownership")

    def test_acceptance_definition_cannot_be_empty(self) -> None:
        acceptance = self.roadmap_item()["acceptance_ids"][0]
        definition = self.root / self.backlog["product_roadmap"]["definition"]
        text, count = re.subn(r"^\| " + re.escape(acceptance) + r" \|.*$",
                             f"| {acceptance} |   |", definition.read_text(),
                             flags=re.MULTILINE)
        self.assertEqual(count, 1)
        definition.write_text(text)
        self.assert_rejected(f"Empty roadmap acceptance definition: {acceptance}")

    def test_unknown_requirement_acceptance_fails(self) -> None:
        requirement = self.backlog["requirements"][0]
        requirement.setdefault("product_acceptance_ids", []).append("R999-A1")
        self.assert_rejected("unknown product acceptance R999-A1")

    def test_upgrade_cannot_lose_reverse_requirement_coverage(self) -> None:
        item = self.roadmap_item()
        requirement = next(req for req in self.backlog["requirements"]
                           if req["id"] == item["existing_requirement_ids"][0])
        requirement.pop("product_acceptance_ids", None)
        self.assert_rejected(f"{item['id']}/{requirement['id']} missing reverse product acceptance coverage")

    def test_roadmap_counts_must_match_actual_items(self) -> None:
        self.backlog["counts"]["candidate_extensions"] += 1
        self.assert_rejected("Backlog count mismatch: candidate_extensions")

    def test_release_cannot_bypass_mandatory_packages(self) -> None:
        release = next(work for work in self.backlog["work_packages"]
                       if work["id"] == "P10-01")
        release["depends_on"] = []
        self.assert_rejected("P10-01 can bypass mandatory prior-phase packages")


    def test_report_creates_nested_directories_and_can_replace_its_own_report(self) -> None:
        relative = "evidence/validator-report/new/nested/report.txt"
        for _ in range(2):
            result = self.run_validator("--report", relative)
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertEqual((self.root / relative).read_text(), result.stdout)

    def test_report_cannot_escape_project(self) -> None:
        outside = self.root.parent / "outside-validator-report.txt"
        result = self.run_validator("--report", str(outside))
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("Report path must stay inside the project", result.stdout)
        self.assertFalse(outside.exists(), "Rejected report must not create an outside file")
        self.assertNotIn("Traceback", result.stdout)

    def test_invalid_json_reports_a_clean_failure(self) -> None:
        (self.root / "docs/status.json").write_text("{not valid JSON")
        self.assert_rejected("Cannot read docs/status.json")

    def test_missing_json_reports_a_clean_failure(self) -> None:
        (self.root / "output/zero-feature-parity.json").unlink()
        self.assert_rejected("Cannot read output/zero-feature-parity.json")

    def test_phase_assignment_checks_existing_package_phase(self) -> None:
        phase = next(item for item in self.backlog["phases"] if item["id"] == "P1")
        phase["work_packages"].append("P0-02")
        self.assert_rejected("P0-02 assigned to inconsistent phase")

    def test_all_registered_roles_are_a_valid_package_review_set(self) -> None:
        self.package_without_dependencies()["review_roles"] = self.backlog["roles"][:]
        result = self.run_validator()
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_all_defined_qa_cases_form_a_valid_requirement_subset(self) -> None:
        self.backlog["requirements"][0]["qa_case_ids"] = [
            item["id"] for item in self.backlog["verification_registry"]["qa_cases"]]
        result = self.run_validator()
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_unknown_dependency_is_reported_without_dag_crash(self) -> None:
        self.package_without_dependencies()["depends_on"] = ["P999-99"]
        self.assert_rejected("P0-02 unknown dependency P999-99")

    def test_unknown_package_phase_with_known_dependency_is_reported_cleanly(self) -> None:
        work = next(item for item in self.backlog["work_packages"] if item["id"] == "P1-01")
        self.assertTrue(work["depends_on"])
        work["phase_id"] = "P999"
        self.assert_rejected("P1-01 has an unknown phase")

    def test_mandatory_package_cannot_wait_for_later_phase(self) -> None:
        work = next(item for item in self.backlog["work_packages"] if item["id"] == "P8-06")
        work["depends_on"].append("P9-02")
        self.assert_rejected("P8-06 mandatory work depends on later-phase package P9-02")

    def test_optional_dependency_cycle_is_detected(self) -> None:
        first = self.package_without_dependencies()
        second = next(work for work in self.backlog["work_packages"] if work["id"] == "P0-03")
        first["optional_depends_on"] = [second["id"]]
        second["optional_depends_on"] = [first["id"]]
        self.assert_rejected("Cycle in work dependencies")

    def test_required_dependency_cycle_is_reported_without_ancestor_recursion(self) -> None:
        first = self.package_without_dependencies()
        second = next(work for work in self.backlog["work_packages"] if work["id"] == "P0-03")
        first["depends_on"] = [second["id"]]
        second["depends_on"] = [first["id"]]
        self.assert_rejected("Cycle in work dependencies")

    def test_requirement_cannot_lose_reverse_package_link(self) -> None:
        requirement = self.backlog["requirements"][0]
        package_id = requirement["work_packages"][0]
        package = next(work for work in self.backlog["work_packages"] if work["id"] == package_id)
        package["requirement_ids"].remove(requirement["id"])
        self.assert_rejected(f"{requirement['id']}/{package_id} missing reverse requirement link")

    def test_package_cannot_keep_a_requirement_that_no_longer_references_it(self) -> None:
        requirement = next(item for item in self.backlog["requirements"]
                           if len(item["work_packages"]) > 1)
        package_id = requirement["work_packages"].pop(0)
        self.assert_rejected(f"{package_id}/{requirement['id']} invalid reverse requirement link")

    def test_existing_upgrade_acceptance_cannot_attach_to_unrelated_requirement(self) -> None:
        upgrade = self.roadmap_item()
        requirement = next(item for item in self.backlog["requirements"]
                           if item["id"] not in upgrade["existing_requirement_ids"])
        requirement.setdefault("product_acceptance_ids", []).append(upgrade["acceptance_ids"][0])
        self.assert_rejected("lacks matching existing-scope ownership")

    def test_mandatory_work_cannot_require_an_optional_package(self) -> None:
        self.package_without_dependencies()["depends_on"] = ["P9-04"]
        self.assert_rejected("P0-02 mandatory work is blocked by optional P9-04")

    def test_ready_work_cannot_precede_unverified_dependency(self) -> None:
        work = next(item for item in self.backlog["work_packages"] if item["id"] == "P1-01")
        work["state"] = "ready"
        dependency = work["depends_on"][0]
        dependency_work = next(item for item in self.backlog["work_packages"]
                               if item["id"] == dependency)
        dependency_work["state"] = "planned"
        self.assert_rejected(f"P1-01 state ready precedes verified dependency {dependency}")

    def test_empty_handoff_is_rejected_before_file_lookup(self) -> None:
        work = self.package_without_dependencies()
        work.update(state="implemented", evidence=["evidence/planning/validation.txt"], handoff="")
        result = self.run_validator()
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("P0-02 implemented without a handoff", result.stdout)
        self.assertNotIn("P0-02 missing handoff file:", result.stdout)
        self.assertNotIn("Traceback", result.stdout)

    def test_incomplete_claim_cannot_pass_on_owner_alone(self) -> None:
        status = json.loads((self.root / "docs/status.json").read_text())
        status["active_claims"] = [{"task_id": "validator-fixture", "work_package_id": "P0-02",
                                    "owner": "synthetic-owner", "paths": []}]
        self.write_status(status)
        self.assert_rejected("Incomplete active claim")

    def test_active_claim_requires_a_known_package_and_unique_task(self) -> None:
        status = json.loads((self.root / "docs/status.json").read_text())
        claim = {"task_id": "validator-fixture", "work_package_id": "P0-02",
                 "owner": "synthetic-owner", "paths": ["Contracts/"]}
        status["active_claims"] = [claim]
        self.write_status(status)
        result = self.run_validator()
        self.assertEqual(result.returncode, 0, result.stdout)

        for claims, message in (
            ([{**claim, "work_package_id": "P999-99"}], "Claim references missing package"),
            ([claim, claim.copy()], "Duplicate active task claim"),
        ):
            with self.subTest(message=message):
                status["active_claims"] = claims
                self.write_status(status)
                self.assert_rejected(message)

    def test_broken_local_markdown_link_is_rejected(self) -> None:
        path = self.root / "docs/validator-broken-link.md"
        path.write_text("[Missing fixture](missing-validator-fixture.txt)\n")
        self.assert_rejected("Broken local link in docs/validator-broken-link.md")

    def test_not_applicable_registry_entry_requires_both_applicability_and_reason(self) -> None:
        entry = self.backlog["verification_registry"]["qa_cases"][0]
        entry.update(state="not_applicable", applicability="Synthetic fixture", reason="")
        self.assert_rejected(f"{entry['id']} skipped without a conditional applicability reason")

    def test_verified_required_feature_accepts_passed_qa_and_verified_packages(self) -> None:
        self.verified_requirement("fasting.start", "passed")
        result = self.run_validator()
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_optional_verified_feature_can_explain_nonapplicable_qa(self) -> None:
        self.verified_requirement("enh.live_activity", "not_applicable")
        result = self.run_validator()
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_required_verified_feature_cannot_treat_nonapplicable_qa_as_passed(self) -> None:
        _, case = self.verified_requirement("fasting.start", "not_applicable")
        self.assert_rejected(f"fasting.start verified before full QA case {case}")

    def test_optional_verified_feature_cannot_skip_an_unrun_qa_case(self) -> None:
        _, case = self.verified_requirement("enh.live_activity", "not_run")
        self.assert_rejected(f"enh.live_activity verified before full QA case {case}")

    def test_verified_requirement_requires_its_mandatory_package(self) -> None:
        requirement, _ = self.verified_requirement("fasting.start", "passed")
        package_id = next(wid for wid in requirement["work_packages"]
                          if next(work for work in self.backlog["work_packages"]
                                  if work["id"] == wid)["mandatory"])
        package = next(work for work in self.backlog["work_packages"] if work["id"] == package_id)
        package["state"] = "planned"
        self.assert_rejected(f"fasting.start verified before package {package_id}")

    def test_passed_phase_requires_all_verified_packages_and_accepts_complete_fixture(self) -> None:
        self.synthetic_completion()
        status = json.loads((self.root / "docs/status.json").read_text())
        gate = next(item for item in status["phase_gates"] if item["phase_id"] == "P0")
        gate.update(state="passed", reviewer="synthetic-independent-reviewer",
                    evidence=["evidence/validator-fixture/structural-only.txt"])
        self.write_status(status)
        result = self.run_validator()
        self.assertEqual(result.returncode, 0, result.stdout)


class PlanningValidatorPrimitiveTests(unittest.TestCase):
    """Focused schema/helper checks avoid unnecessary full-workspace copies."""

    def setUp(self) -> None:
        self.validator = load_cli_subject("validate_plan")
        self.validator.ERRORS.clear()
        self.addCleanup(self.validator.ERRORS.clear)
        self.backlog = json.loads((PROJECT / "docs/backlog.json").read_text())

    def check_roadmap(self, backlog: dict) -> dict:
        self.validator.ERRORS.clear()
        return self.validator.validate_roadmap(
            backlog, {item["id"]: item for item in backlog["requirements"]},
            {item["id"]: item for item in backlog["work_packages"]}, set(backlog["roles"]))

    def test_empty_id_does_not_become_a_valid_index_key_without_error(self) -> None:
        self.validator.unique_index([{"id": ""}], "fixture")
        self.assertIn("Missing fixture ID", self.validator.ERRORS)

    def test_empty_roadmap_is_explicitly_rejected(self) -> None:
        self.backlog["product_roadmap"] = {}
        self.check_roadmap(self.backlog)
        self.assertIn("Missing product roadmap metadata", self.validator.ERRORS)

    def test_roadmap_requires_a_nonblank_scope_policy(self) -> None:
        self.backlog["product_roadmap"]["scope_policy"] = "  "
        self.check_roadmap(self.backlog)
        self.assertIn("Product roadmap has no scope policy", self.validator.ERRORS)

    def test_definition_wrong_type_and_missing_file_fail_cleanly(self) -> None:
        for definition in (42, "docs/validator-nonexistent-definition.md"):
            with self.subTest(definition=definition):
                self.backlog["product_roadmap"]["definition"] = definition
                self.check_roadmap(self.backlog)
                self.assertIn("Product roadmap definition file is missing", self.validator.ERRORS)

    def test_roadmap_requires_at_least_one_item(self) -> None:
        self.backlog["product_roadmap"]["items"] = []
        self.check_roadmap(self.backlog)
        self.assertIn("Product roadmap has no items", self.validator.ERRORS)

    def test_roadmap_title_cannot_be_blank(self) -> None:
        item = self.backlog["product_roadmap"]["items"][0]
        item["title"] = " "
        self.check_roadmap(self.backlog)
        self.assertIn(f"{item['id']} has no title", self.validator.ERRORS)

    def test_roadmap_reviewers_must_be_nonempty_and_known(self) -> None:
        item = self.backlog["product_roadmap"]["items"][0]
        for roles in ([], ["unknown-role"]):
            with self.subTest(roles=roles):
                item["review_roles"] = roles
                self.check_roadmap(self.backlog)
                self.assertIn(f"{item['id']} invalid review roles", self.validator.ERRORS)

    def test_roadmap_acceptance_list_cannot_be_empty(self) -> None:
        item = self.backlog["product_roadmap"]["items"][0]
        item["acceptance_ids"] = []
        self.check_roadmap(self.backlog)
        self.assertIn(f"{item['id']} missing or duplicate acceptance IDs", self.validator.ERRORS)

    def test_acceptance_id_must_match_its_item_namespace(self) -> None:
        item = self.backlog["product_roadmap"]["items"][0]
        item["acceptance_ids"].append("wrong-namespace")
        self.check_roadmap(self.backlog)
        self.assertIn(f"{item['id']} invalid acceptance ID wrong-namespace", self.validator.ERRORS)

    def test_all_known_roles_are_a_valid_roadmap_review_set(self) -> None:
        item = self.backlog["product_roadmap"]["items"][0]
        item["review_roles"] = self.backlog["roles"][:]
        self.check_roadmap(self.backlog)
        self.assertEqual(self.validator.ERRORS, [])



if __name__ == "__main__":
    unittest.main()
