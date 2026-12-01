"""Synthetic CLI checks for mixed Python, Swift, and browser mutation evidence."""

import contextlib
import copy
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

from cli_subject import load_cli_subject

mutation = load_cli_subject("mutation_test")
phase_gate = load_cli_subject("phase_gate")


class MixedPhaseGateTests(unittest.TestCase):
    APPROVAL_FILE = "approval.json"

    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name)
        (self.root / "docs").mkdir()
        (self.root / "domain.py").write_text(
            "\n".join(f"match_{index} = value == {index}" for index in range(7))
        )
        (self.root / "test_domain.py").write_text("# synthetic test identity\n")
        (self.root / "Study.swift").write_text("let fixture = true\n")
        (self.root / "StudyTests.swift").write_text("// synthetic test identity\n")
        (self.root / "swift-tool.lock").write_text("fixture-tool 1.0.0\n")
        (self.root / "review.txt").write_text("synthetic package review\n")
        (self.root / "handoff.md").write_text("# Synthetic handoff\n")
        self.backlog = {
            "phases": [{"id": "P0"}],
            "work_packages": [
                {
                    "id": "P0-05",
                    "phase_id": "P0",
                    "mandatory": True,
                    "state": "verified",
                    "evidence": ["review.txt"],
                    "handoff": "handoff.md",
                }
            ],
        }
        self.gate_policy = {"phase_id": "P0", "required_work_packages": ["P0-05"]}
        python_group = {
            "source": "domain.py",
            "tests": ["test_domain.py"],
            "command": ["python3", "test_domain.py"],
        }
        self.python_plan = {
            "phase": "P0",
            "phase_scope_complete": False,
            "groups": [python_group],
        }
        self.swift_plan = {
            "phase": "P0",
            "sources": ["Study.swift"],
            "tests": ["StudyTests.swift"],
            "inputs": ["swift-tool.lock"],
            "input_hashes": self.hashes(["Study.swift", "StudyTests.swift", "swift-tool.lock"]),
            "tool_version": "fixture-tool 1.0.0",
            "inventory": [
                {"source": "Study.swift", "id": f"point-{index}"} for index in range(33)
            ],
        }
        self.plan = {
            "format": "mixed-v1",
            "phase": "P0",
            "phase_scope_complete": True,
            "sources": ["domain.py", "Study.swift"],
            "components": {
                "python": {"operator_set": "python-ast-v1", "plan": "python.json"},
                "swift": {"operator_set": "swift-assertion-v1", "plan": "swift.json"},
            },
        }
        self.python_report = {
            "schema_version": 1,
            "phase": "P0",
            "operator_set": "python-ast-v1",
            "source_hashes": self.hashes(["domain.py"]),
            "test_hashes": self.hashes(["test_domain.py"]),
            "input_hashes": {},
            "baselines": [
                {
                    "source": python_group["source"],
                    "command": python_group["command"],
                    "state": "passed",
                    "exit_code": 0,
                }
            ],
            "results": [
                {**row, "source": "domain.py", "state": "killed", "exit_code": 1}
                for row in mutation.candidates((self.root / "domain.py").read_text())
            ],
        }
        self.swift_report = {
            "operator_set": "swift-assertion-v1",
            "phase": "P0",
            "input_hashes": self.hashes(["Study.swift", "StudyTests.swift", "swift-tool.lock"]),
            "tool_version": self.swift_plan["tool_version"],
            "baseline": "passed",
            "results": [
                {**row, "state": "assertion_killed"} for row in self.swift_plan["inventory"]
            ],
        }
        self.report = {
            "format": "mixed-v1",
            "phase": "P0",
            "components": {"python": self.python_report, "swift": self.swift_report},
        }
        self.freeze_component("python", self.python_plan)
        self.freeze_component("swift", self.swift_plan)

    def write_json(self, name, value):
        path = self.root / name
        path.write_text(json.dumps(value))
        return path

    def hashes(self, names):
        return {name: mutation.digest(self.root / name) for name in names}

    def freeze_component(self, name, definition):
        spec = self.plan["components"][name]
        digest = mutation.digest(self.write_json(spec["plan"], definition))
        spec["plan_sha256"] = digest
        self.report["components"][name]["plan_sha256"] = digest

    def configure_approval(self):
        self.gate_policy.setdefault("mutation_evidence", {
            "format": "mixed-v1",
            "approval_file": self.APPROVAL_FILE,
        })

    def attach_browser_map(self):
        sources = {
            "map.html": "<script>\n(() => { const visible = id === active; })();</script>",
            "map-fixture.js": "// Synthetic browser fixture",
            "scripts/tests/check_implementation_map_browser.py": "# Synthetic browser runner fixture",
        }
        for name, text in sources.items():
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text)
        plan = {
            "phase": "P0", "browser": "Fixture Chrome 1.0", "operator_set": "browser-map-v1",
            "source": "map.html", "test": "map-fixture.js",
            "mutations": [{"id": "visible-panel", "original": "id === active", "replacement": "id !== active"}],
        }
        baseline = {"state": "passed", "exit_code": 0, "checks": 1, "failures": [], "viewerErrors": []}
        browser_report = {
            "phase": "P0", "browser": plan["browser"], "operator_set": plan["operator_set"],
            "phase_scope_complete": False, "baseline": baseline,
            "results": [{"id": "visible-panel", "state": "killed", "observed": {
                **baseline, "state": "failed", "failures": ["visible panel"],
            }}],
        }
        self.plan["sources"].append("map.html")
        self.plan["components"]["browser"] = {"operator_set": "browser-map-v1", "plan": "browser.json"}
        self.report["components"]["browser"] = browser_report
        self.freeze_component("browser", plan)
        browser_report["input_hashes"] = self.hashes([*sources, "browser.json"])
        return browser_report

    def rebind_browser_inventory(self, **changes):
        spec = self.plan["components"]["browser"]
        inventory = json.loads((self.root / spec["plan"]).read_text())
        self.freeze_component("browser", {**inventory, **changes})
        self.report["components"]["browser"]["input_hashes"].update(self.hashes([spec["plan"]]))

    def write_status(self):
        return self.write_json("docs/status.json", {"phase_gates": [self.gate_policy]})

    def run_gate(self, *, bind_report=True, approve_evidence=False):
        plan = self.write_json("mixed.json", self.plan)
        if bind_report:
            self.report["plan_sha256"] = mutation.digest(plan)
        report = self.write_json("report.json", self.report)
        if approve_evidence:
            self.configure_approval()
            self.write_json(self.APPROVAL_FILE, {
                "approved_plan_sha256": mutation.digest(plan),
                "approved_report_sha256": mutation.digest(report),
            })
        self.write_status()
        self.write_json("docs/backlog.json", self.backlog)
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = phase_gate.main(
                [
                    "--root", str(self.root), "--phase", "P0",
                    "--plan", str(plan), "--mutations", str(report),
                ]
            )
        result = json.loads(output.getvalue())
        self.assertEqual(result["passed"], code == 0, result)
        return result

    def assert_blocked(self, message, **kwargs):
        result = self.run_gate(**kwargs)
        self.assertFalse(result["passed"], result)
        self.assertIn(message, "\n".join(result["blockers"]))

    def test_complete_mixed_run_requires_verified_package(self):
        self.assertEqual(self.run_gate(), {"phase": "P0", "passed": True, "blockers": []})
        self.backlog["work_packages"][0]["state"] = "implemented"
        self.assert_blocked("package not verified: P0-05")

    def test_pool_can_pass_despite_component_below_threshold(self):
        self.python_report["results"][0].update(state="survived", exit_code=0)
        self.assertEqual(len(self.python_report["results"]), 7)
        self.assertEqual(len(self.swift_report["results"]), 33)
        self.assertTrue(self.run_gate()["passed"])

    def test_exactly_95_percent_fails_despite_claimed_success(self):
        self.python_report["results"][0].update(state="survived", exit_code=0)
        self.swift_report["results"][0]["state"] = "survived"
        self.report["summary"] = {"passed": True, "kill_rate": 1.0}
        self.assert_blocked("strictly greater than 95%")

    def test_browser_assertion_contributes_to_the_pooled_rate(self):
        for row in self.swift_report["results"][:2]:
            row["state"] = "survived"
        self.assertFalse(self.run_gate()["passed"])
        component = self.attach_browser_map()
        self.assertTrue(self.run_gate()["passed"])
        component["results"][0].update(state="survived", observed=component["baseline"].copy())
        self.assert_blocked("strictly greater than 95%")

    def test_browser_rejects_unproven_kills_and_stale_inputs(self):
        component = self.attach_browser_map()
        row, = component["results"]
        observation = row["observed"].copy()
        for invalid in (
            {"failures": []}, {"checks": 0}, {"exit_code": 65}, {"state": "infrastructure_error"},
            {"failures": ["first named assertion", "second named assertion"]},
            {"failures": [" "]}, {"failures": [7]},
            {"viewerErrors": [{}]},
            {"viewerErrors": [{"name": "SyntaxError", "message": "invalid script"}]},
        ):
            with self.subTest(invalid=invalid):
                row["observed"] = {**observation, **invalid}
                self.assert_blocked("browser outcome lacks")
        row["observed"] = observation
        (self.root / "map-fixture.js").write_text("// Changed fixture")
        self.assert_blocked("browser mutation inputs changed")

    def test_browser_rejects_unbound_roster_and_drifted_anchor(self):
        component = self.attach_browser_map()
        row, = component["results"]
        component["results"].append(row.copy())
        self.assert_blocked("browser mutation inventory is missing, duplicated or unexpected")
        component["results"] = [row]
        (self.root / "map.html").write_text("<script>\n(() => { const visible = true; })();</script>")
        component["input_hashes"]["map.html"] = mutation.digest(self.root / "map.html")
        self.assert_blocked("browser mutation anchors are ambiguous or changed")

    def test_browser_rejects_mismatched_profile_scope_or_version(self):
        component = self.attach_browser_map()
        for field, value, message in (
            ("operator_set", "unrecognized-browser", "unsupported browser mutation component format"),
            ("phase_scope_complete", True, "unsupported browser mutation component format"),
            ("browser", "Different Chrome 1.0", "browser version differs or is unpinned"),
        ):
            with self.subTest(field=field):
                saved = component[field]
                component[field] = value
                self.assert_blocked(message)
                component[field] = saved
        self.rebind_browser_inventory(browser=" ")
        component["browser"] = " "
        self.assert_blocked("browser version differs or is unpinned")

    def test_browser_baseline_requires_assertions_and_clean_viewer(self):
        component = self.attach_browser_map()
        baseline = component["baseline"]
        for changes in ({"checks": 0}, {"viewerErrors": [{"name": "Error", "message": "viewer failed"}]}):
            with self.subTest(changes=changes):
                component["baseline"] = {**baseline, **changes}
                self.assert_blocked("browser unmodified baseline did not pass")

    def test_browser_survivor_requires_completed_passing_observation(self):
        component = self.attach_browser_map()
        row, = component["results"]
        baseline = component["baseline"]
        row.update(state="survived", observed=baseline.copy())
        self.assertTrue(self.run_gate()["passed"])
        for changes in (
            {"state": "failed"},
            {"failures": ["visible panel"]},
            {"viewerErrors": [{"name": "Error", "message": "viewer failed"}]},
        ):
            with self.subTest(changes=changes):
                row["observed"] = {**baseline, **changes}
                self.assert_blocked("browser outcome lacks behavioral classification proof")

    def test_browser_requires_a_discoverable_viewer_section(self):
        component = self.attach_browser_map()
        path = self.root / "map.html"
        path.write_text(path.read_text().replace("<script>\n", "<script>"))
        component["input_hashes"]["map.html"] = mutation.digest(path)
        self.assert_blocked("browser viewer or mutation inventory is missing")

    def test_browser_rejects_invalid_id_even_when_report_matches(self):
        component = self.attach_browser_map()
        for point in (" ", 7):
            with self.subTest(point=point):
                self.rebind_browser_inventory(mutations=[{
                    "id": point, "original": "id === active", "replacement": "id !== active",
                }])
                component["results"][0]["id"] = point
                self.assert_blocked("browser mutation inventory is missing, duplicated or unexpected")

    def test_required_phase_profiles_cannot_omit_the_browser(self):
        self.configure_approval()
        self.gate_policy["mutation_evidence"]["required_operator_sets"] = [
            "python-ast-v1", "swift-assertion-v1", "browser-map-v1",
        ]
        self.gate_policy["mutation_evidence"]["required_sources"] = self.plan["sources"] + ["map.html"]
        self.assert_blocked("phase mutation operator sets differ", approve_evidence=True)
        self.attach_browser_map()
        self.assertTrue(self.run_gate(approve_evidence=True)["passed"])

    def test_required_phase_scope_cannot_omit_native_sources(self):
        self.attach_browser_map()
        self.configure_approval()
        policy = self.gate_policy["mutation_evidence"]
        sources = self.plan["sources"].copy()
        policy["required_operator_sets"] = ["python-ast-v1", "swift-assertion-v1", "browser-map-v1"]
        self.assert_blocked("phase mutation source paths differ", approve_evidence=True)
        policy["required_sources"] = None
        self.assert_blocked("phase mutation source paths differ", approve_evidence=True)
        policy["required_sources"] = sources + ["NativeStudyView.swift"]
        self.assert_blocked("phase mutation source paths differ", approve_evidence=True)
        policy["required_sources"] = sources + sources[:1]
        self.assert_blocked("phase mutation source paths differ", approve_evidence=True)
        policy["required_sources"] = []
        self.assert_blocked("phase mutation source paths differ", approve_evidence=True)
        policy["required_sources"] = sources
        self.assertTrue(self.run_gate(approve_evidence=True)["passed"])

    def test_rejects_partial_or_wrong_phase_reports(self):
        self.plan["phase_scope_complete"] = False
        self.assert_blocked("does not cover complete phase scope")
        self.plan["phase_scope_complete"] = True
        self.report["phase"] = "P1"
        self.assert_blocked("mutation phase differs")
        self.report["phase"] = "P0"
        self.swift_report["phase"] = "P1"
        self.assert_blocked("component phase differs")

    def test_rejects_missing_or_extra_component(self):
        missing = self.report["components"].pop("swift")
        self.assert_blocked("component set differs")
        self.report["components"]["swift"] = missing
        self.report["components"]["extra"] = missing
        self.assert_blocked("component set differs")

    def test_rejects_malformed_component_and_report_shapes(self):
        components = self.plan["components"]
        self.plan["components"] = ["python", "swift"]
        self.assert_blocked("component set differs")
        self.plan["components"] = components
        self.swift_report["results"] = [{"source": "Study.swift"}]
        self.assert_blocked("malformed gate input")

    def test_rejects_missing_extra_or_duplicate_swift_results(self):
        rows = copy.deepcopy(self.swift_report["results"])
        forged = {**rows[-1], "id": "unlisted"}
        for outcome in ([], rows[:-1], rows + [rows[0]], rows[:-1] + [forged]):
            with self.subTest(result_count=len(outcome)):
                self.swift_report["results"] = outcome
                self.assert_blocked("mutant inventory")

    def test_rejects_missing_python_candidate(self):
        self.python_report["results"].pop()
        self.assert_blocked("missing, duplicate or unexpected mutant")

    def test_component_scope_cannot_omit_or_repeat_claimed_source(self):
        for sources in (["domain.py"], ["domain.py", "Study.swift", "Study.swift"]):
            with self.subTest(sources=sources):
                self.plan["sources"] = sources
                self.assert_blocked("source scope is incomplete, overlapping, or unexpected")

    def test_rejects_fresh_report_for_an_unpinned_replacement_inventory(self):
        self.swift_plan["inventory"].pop()
        self.swift_report["results"].pop()
        path = self.write_json("swift.json", self.swift_plan)
        self.swift_report["plan_sha256"] = mutation.digest(path)
        self.assert_blocked("approved component inventory changed")

    def test_rejects_stale_mixed_document_binding(self):
        self.assertTrue(self.run_gate()["passed"])
        self.plan["sources"].reverse()
        self.assert_blocked("mixed mutation report or plan changed", bind_report=False)

    def test_rejects_stale_swift_source_test_and_configuration(self):
        for name in ("Study.swift", "StudyTests.swift", "swift-tool.lock"):
            with self.subTest(path=name):
                path = self.root / name
                original = path.read_text()
                path.write_text(original + "\n")
                self.assert_blocked("Swift source, test, or configuration changed")
                path.write_text(original)

    def test_rejects_stale_swift_discovery_even_with_fresh_report_hashes(self):
        (self.root / "Study.swift").write_text("let fixture = false\n")
        self.swift_report["input_hashes"].update(self.hashes(["Study.swift"]))
        self.assert_blocked("Swift inventory discovery inputs changed")

    def test_rejects_swift_profile_or_report_inventory_binding(self):
        for field, value in (("operator_set", "unrecognized-swift"), ("plan_sha256", "0" * 64)):
            with self.subTest(field=field):
                saved = self.swift_report[field]
                self.swift_report[field] = value
                self.assert_blocked("Swift report or inventory version differs")
                self.swift_report[field] = saved

    def test_rejects_duplicate_swift_inputs_even_when_hashes_match(self):
        self.swift_plan["inputs"].append("swift-tool.lock")
        self.freeze_component("swift", self.swift_plan)
        self.assert_blocked("malformed gate input: ValueError")

    def test_swift_configuration_inputs_are_required(self):
        self.swift_plan["inputs"] = []
        del self.swift_plan["input_hashes"]["swift-tool.lock"]
        del self.swift_report["input_hashes"]["swift-tool.lock"]
        self.freeze_component("swift", self.swift_plan)
        self.assert_blocked("Swift inventory requires source, test, and configuration inputs")

    def test_swift_tool_version_must_be_pinned_even_when_values_match(self):
        self.swift_plan["tool_version"] = self.swift_report["tool_version"] = " "
        self.freeze_component("swift", self.swift_plan)
        self.assert_blocked("Swift inventory must pin the mutation tool")

    def test_unsupported_mutation_operator_is_reported(self):
        self.plan["components"]["swift"]["operator_set"] = "unrecognized-swift"
        self.assert_blocked("swift: unsupported mutation component operator")

    def test_rejects_empty_mutant_id_even_when_report_matches_inventory(self):
        self.swift_plan["inventory"][0]["id"] = ""
        self.swift_report["results"][0]["id"] = ""
        self.freeze_component("swift", self.swift_plan)
        self.assert_blocked("mutant inventory")

    def test_rejects_stale_python_test(self):
        (self.root / "test_domain.py").write_text("# changed synthetic test\n")
        self.assert_blocked("stale mutation input: test_domain.py")

    def test_rejects_failed_baseline_and_mismatched_tool(self):
        self.swift_report["baseline"] = "failed"
        self.assert_blocked("baseline did not pass")
        self.swift_report["baseline"] = "passed"
        self.swift_report["tool_version"] = "different-tool 1.0.0"
        self.assert_blocked("Swift mutation tool differs")

    def test_rejects_invalid_timeout_infrastructure_and_unknown_states(self):
        for state in ("invalid", "timeout", "infrastructure_error", "unknown"):
            with self.subTest(state=state):
                self.swift_report["results"][0]["state"] = state
                self.assert_blocked("non-behavioral or incomplete results")
        self.swift_report["results"][0]["state"] = "assertion_killed"
        self.python_report["results"][0].update(state="infrastructure_error", exit_code=1)
        self.assert_blocked("mutant exit code contradicts result")

    def test_rejects_direct_or_symlink_escape_for_component_definition(self):
        with tempfile.TemporaryDirectory() as outside:
            external = Path(outside) / "swift.json"
            external.write_bytes((self.root / "swift.json").read_bytes())
            (self.root / "linked.json").symlink_to(external)
            for name in (str(external), "linked.json", "../outside.json"):
                with self.subTest(path=name):
                    self.plan["components"]["swift"]["plan"] = name
                    self.assert_blocked("malformed gate input")

    def test_rejects_swift_input_symlink_outside_workspace_even_with_matching_hash(self):
        with tempfile.TemporaryDirectory() as outside:
            external = Path(outside) / "tool.lock"
            external.write_text("fixture-tool 1.0.0\n")
            (self.root / "swift-tool.lock").unlink()
            (self.root / "swift-tool.lock").symlink_to(external)
            self.assert_blocked("malformed gate input")

    def test_configured_policy_requires_both_explicit_approvals(self):
        self.configure_approval()
        self.write_json(self.APPROVAL_FILE, {
            "approved_plan_sha256": None,
            "approved_report_sha256": None,
        })
        self.assert_blocked("awaiting independent approval")
        self.assertTrue(self.run_gate(approve_evidence=True)["passed"])
        approval = json.loads((self.root / self.APPROVAL_FILE).read_text())
        approval["approved_report_sha256"] = None
        self.write_json(self.APPROVAL_FILE, approval)
        self.assert_blocked("awaiting independent approval")

    def test_approval_does_not_change_fingerprinted_phase_status(self):
        self.configure_approval()
        before = self.write_status().read_bytes()
        inputs = ["docs/status.json"]
        self.python_plan["groups"][0]["inputs"] = inputs
        self.python_report["input_hashes"] = self.hashes(inputs)
        self.freeze_component("python", self.python_plan)

        self.assertTrue(self.run_gate(approve_evidence=True)["passed"])
        self.assertEqual((self.root / "docs/status.json").read_bytes(), before)
        self.gate_policy["state"] = "passed"
        self.assert_blocked("stale mutation input: docs/status.json")

    def test_configured_policy_rejects_missing_or_external_approval(self):
        self.configure_approval()
        self.assert_blocked("malformed gate input")
        self.assertTrue(self.run_gate(approve_evidence=True)["passed"])
        with tempfile.TemporaryDirectory() as outside:
            external = Path(outside) / self.APPROVAL_FILE
            local = self.root / self.APPROVAL_FILE
            external.write_bytes(local.read_bytes())
            local.unlink()
            local.symlink_to(external)
            self.assert_blocked("malformed gate input")

    def test_configured_policy_rejects_replacement_plan_or_report(self):
        self.assertTrue(self.run_gate(approve_evidence=True)["passed"])
        self.plan["sources"].reverse()
        self.assert_blocked("does not match approved phase inventory")
        self.plan["sources"].reverse()
        self.swift_report["results"][0]["state"] = "survived"
        self.assert_blocked("does not match independently approved evidence")

    def test_configured_policy_cannot_be_bypassed_with_legacy_report(self):
        self.assertTrue(self.run_gate(approve_evidence=True)["passed"])
        self.plan = {**self.python_plan, "phase_scope_complete": True}
        self.report = self.python_report
        self.assert_blocked("phase requires a mixed-v1 mutation plan")
        del self.gate_policy["mutation_evidence"]
        self.assertTrue(self.run_gate()["passed"])


if __name__ == "__main__":
    unittest.main()
