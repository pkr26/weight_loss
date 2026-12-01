"""P0 phase barrier rejects stale, incomplete and exactly-95% evidence."""
import contextlib
import copy
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from cli_subject import CLIEntrypointChecks, load_cli_subject

mutation = load_cli_subject("mutation_test")
phase_gate = load_cli_subject("phase_gate")


class PhaseGateEntrypointTests(CLIEntrypointChecks, unittest.TestCase):
    module_name = "phase_gate"


class PhaseGateTests(unittest.TestCase):

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        (self.root / "docs").mkdir()
        (self.root / "subject.py").write_text("\n".join(f"x{i} = value == {i}" for i in range(100)))
        (self.root / "tests.py").write_text("# synthetic gate fixture, not a real mutation run\n")
        (self.root / "evidence.txt").write_text("engineering review fixture")
        (self.root / "handoff.md").write_text("handoff fixture")
        self.plan = {"phase": "P0", "phase_scope_complete": True, "groups": [{"source": "subject.py", "tests": ["tests.py"],
                                                 "command": ["python3", "tests.py"]}]}
        self.plan_path = self.root / "plan.json"
        self.plan_path.write_text(json.dumps(self.plan))
        self.report = {
            "schema_version": 1, "operator_set": "python-ast-v1", "input_hashes": {},
            "phase": "P0", "plan_sha256": mutation.digest(self.plan_path),
            "source_hashes": {"subject.py": mutation.digest(self.root / "subject.py")},
            "test_hashes": {"tests.py": mutation.digest(self.root / "tests.py")},
            "baselines": [{"source": "subject.py", "command": ["python3", "tests.py"], "state": "passed", "exit_code": 0}],
            "results": [{**item, "source": "subject.py", "state": "killed", "exit_code": 1}
                        for item in mutation.candidates((self.root / "subject.py").read_text())],
            "summary": {"passed": True, "kill_rate": 1.0},
        }
        self.backlog = {"phases": [{"id": "P0"}, {"id": "P1"}], "work_packages": [
            {"id": "P0-01", "phase_id": "P0", "mandatory": True, "state": "verified",
             "evidence": ["evidence.txt"], "handoff": "handoff.md"},
            {"id": "P1-01", "phase_id": "P1", "mandatory": True, "state": "verified",
             "evidence": ["evidence.txt"], "handoff": "handoff.md"}]}
        self.status = {"phase_gates": [
            {"phase_id": "P0", "state": "passed", "reviewer": "fixture reviewer",
             "evidence": ["evidence.txt"], "required_work_packages": ["P0-01"]},
            {"phase_id": "P1", "state": "in_progress", "reviewer": None,
             "evidence": [], "required_work_packages": ["P1-01"]}]}

    def errors(self):
        return phase_gate.check_mutations(self.root, self.plan, self.report, self.plan_path)

    def test_fresh_complete_run_passes(self):
        self.assertEqual(self.errors(), [])

    def test_component_only_plan_cannot_complete_a_phase(self):
        for value in (None, False, "true", 1):
            self.plan["phase_scope_complete"] = value
            self.assertIn("mutation plan does not cover complete phase scope", self.errors())

    def test_strict_threshold_ignores_claimed_score(self):
        for survivors, passes in ((4, True), (5, False), (6, False), (100, False)):
            report = copy.deepcopy(self.report)
            for row in report["results"][:survivors]:
                row["state"] = "survived"
                row["exit_code"] = 0
            errors = phase_gate.check_mutations(self.root, self.plan, report, self.plan_path)
            self.assertEqual(not errors, passes)

    def test_mutation_errors_cannot_count_as_kills(self):
        for state in ("invalid", "timeout", "infrastructure_error", "unrecognized"):
            self.report["results"][0]["state"] = state
            self.assertIn("strictly greater", " ".join(self.errors()))

    def test_phase_and_plan_mismatch_fail(self):
        self.report["phase"] = "P1"
        self.assertIn("mutation phase differs", self.errors())
        self.report["plan_sha256"] = "changed"
        self.assertIn("mutation plan changed", self.errors())

    def test_report_profile_and_exit_codes_must_be_consistent(self):
        for field, value in (("schema_version", 2), ("operator_set", "other")):
            saved = self.report[field]
            self.report[field] = value
            self.assertIn("unsupported mutation report", " ".join(self.errors()))
            self.report[field] = saved
        for code in (1, -9, None, False):
            self.report["baselines"][0]["exit_code"] = code
            self.assertIn("baseline exit code contradicts", " ".join(self.errors()))
        self.report["baselines"][0]["exit_code"] = 0
        for state, code in (("killed", 0), ("killed", -9), ("killed", True),
                            ("survived", 1), ("survived", None)):
            self.report["results"][0].update(state=state, exit_code=code)
            self.assertIn("mutant exit code contradicts", " ".join(self.errors()))

    def test_unittest_evidence_cannot_qualify_a_discovery_abort_or_empty_run(self):
        command = ["python3", "-m", "unittest", "tests"]
        self.plan["groups"][0]["command"] = command
        self.plan_path.write_text(json.dumps(self.plan))
        self.report["plan_sha256"] = mutation.digest(self.plan_path)
        baseline, = self.report["baselines"]
        baseline["command"] = command
        self.assertIn("unittest baseline lacks completed test evidence", " ".join(self.errors()))
        baseline["unittest"] = {"ran": 1, "skipped": 0, "fixture_failure": False, "summary": "OK"}
        for row in self.report["results"]:
            row["unittest"] = {**baseline["unittest"], "summary": "FAILED"}
        self.assertEqual(self.errors(), [])

        receipt = self.report["results"][0]["unittest"]
        for changes in (
            {"ran": 0}, {"ran": 2}, {"skipped": 1},
            {"fixture_failure": True}, {"summary": "OK"},
        ):
            with self.subTest(changes=changes):
                self.report["results"][0]["unittest"] = {**receipt, **changes}
                self.assertIn("unittest mutant lacks completed test evidence", " ".join(self.errors()))

    def test_dependencies_are_hashed_and_stale_inputs_rejected(self):
        self.plan["groups"][0]["inputs"] = ["evidence.txt"]
        self.assertIn("mutation dependency inputs differ", self.errors())
        self.report["input_hashes"] = {"evidence.txt": mutation.digest(self.root / "evidence.txt")}
        self.assertEqual(self.errors(), [])
        (self.root / "evidence.txt").write_text("changed")
        self.assertIn("stale mutation input: evidence.txt", self.errors())

    def test_input_glob_rejects_a_new_changed_or_removed_document(self):
        group = self.plan["groups"][0]
        group["input_globs"] = ["docs/**/*.md"]
        self.plan_path.write_text(json.dumps(self.plan))
        self.report["plan_sha256"] = mutation.digest(self.plan_path)
        first = self.root / "docs/first.md"
        first.write_text("original")
        self.report["input_hashes"] = {"docs/first.md": mutation.digest(first)}
        self.assertEqual(self.errors(), [])

        nested = self.root / "docs/nested"
        nested.mkdir()
        second = nested / "second.md"
        second.write_text("additional input")
        self.assertIn("mutation dependency inputs differ", self.errors())
        self.report["input_hashes"]["docs/nested/second.md"] = mutation.digest(second)
        self.assertEqual(self.errors(), [])

        first.write_text("changed")
        self.assertIn("stale mutation input: docs/first.md", self.errors())
        second.unlink()
        self.assertIn("mutation dependency inputs differ", self.errors())

    def test_input_hash_sets_must_be_complete(self):
        for category, message in (("source_hashes", "mutation source"), ("test_hashes", "mutation test")):
            with self.subTest(category=category):
                saved = self.report[category]
                self.report[category] = {}
                self.assertIn(message, " ".join(self.errors()))
                self.report[category] = {**saved, "evidence.txt": mutation.digest(self.root / "evidence.txt")}
                self.assertIn(message, " ".join(self.errors()))
                self.report[category] = saved

    def test_unexpected_report_paths_never_reach_the_filesystem(self):
        self.report["source_hashes"]["/outside/private.py"] = "untrusted"
        self.report["test_hashes"]["../private.py"] = "untrusted"
        self.report["input_hashes"]["unexpected-symlink.py"] = "untrusted"
        with patch.object(phase_gate, "digest", wraps=mutation.digest) as observed:
            errors = self.errors()
        self.assertIn("mutation source coverage differs or is empty", errors)
        self.assertIn("mutation test coverage differs or is empty", errors)
        self.assertIn("mutation dependency inputs differ", errors)
        expected = {self.plan_path, self.root / "subject.py", self.root / "tests.py"}
        self.assertEqual({call.args[0] for call in observed.call_args_list}, expected)

    def test_empty_plan_and_tests_fail(self):
        self.plan["groups"] = []
        self.assertIn("source coverage differs or is empty", " ".join(self.errors()))
        self.plan["groups"] = [{"source": "subject.py", "tests": [], "command": ["python3", "tests.py"]}]
        with self.assertRaisesRegex(ValueError, "test files"):
            self.errors()

    def test_stale_source_and_test_fail(self):
        for relative in ("subject.py", "tests.py"):
            original = (self.root / relative).read_text()
            (self.root / relative).write_text(original + "\n# changed\n")
            self.assertIn("stale mutation input: " + relative, self.errors())
            (self.root / relative).write_text(original)

    def test_missing_duplicate_or_failed_baseline_fails(self):
        baseline = copy.deepcopy(self.report["baselines"])
        self.report["baselines"] = []
        self.assertIn("missing or duplicate test baseline", self.errors())
        self.report["baselines"] = baseline * 2
        self.assertIn("missing or duplicate test baseline", self.errors())
        self.report["baselines"] = baseline
        self.report["baselines"][0]["state"] = "failed"
        self.assertIn("baseline tests failed", self.errors())
        self.report["baselines"][0]["command"] = ["true"]
        self.assertIn("baseline test command differs", self.errors())

    def test_mutant_set_cannot_be_sampled_duplicated_or_invented(self):
        rows = copy.deepcopy(self.report["results"])
        for modified in ([], rows[:-1], rows + [rows[0]],
                         rows[:-1] + [{**rows[-1], "index": 99999}],
                         rows[:-1] + [{**rows[-1], "operator": "forged"}],
                         rows[:-1] + [{**rows[-1], "replacement": "other"}]):
            self.report["results"] = modified
            self.assertIn("missing, duplicate or unexpected mutant", self.errors())

    def test_mandatory_packages_and_prior_phase(self):
        self.assertEqual(phase_gate.check_packages(self.root, self.backlog, self.status, "P0"), [])
        self.assertEqual(phase_gate.check_packages(self.root, self.backlog, self.status, "P1"), [])
        self.status["phase_gates"][0]["state"] = "in_progress"
        self.assertIn("prior phase has not passed: P0", phase_gate.check_packages(self.root, self.backlog, self.status, "P1"))
        self.assertEqual(phase_gate.check_packages(self.root, self.backlog, self.status, "P99"), ["unknown phase"])
        self.backlog["work_packages"][0]["state"] = "implemented"
        self.assertIn("package not verified: P0-01", phase_gate.check_packages(self.root, self.backlog, self.status, "P0"))
        self.backlog["work_packages"][0]["mandatory"] = False
        self.assertIn("phase has no mandatory packages", phase_gate.check_packages(self.root, self.backlog, self.status, "P0"))

    def test_prior_phase_evidence_review_and_packages_cannot_be_skipped(self):
        gate = self.status["phase_gates"][0]
        for state in ("verified", "blocked", "not_started"):
            gate["state"] = state
            self.assertIn("prior phase has not passed: P0", phase_gate.check_packages(self.root, self.backlog, self.status, "P1"))
        gate["state"] = "passed"
        for key, bad in (("reviewer", None), ("evidence", []), ("required_work_packages", [])):
            saved = gate[key]
            gate[key] = bad
            self.assertTrue(phase_gate.check_packages(self.root, self.backlog, self.status, "P1"))
            gate[key] = saved
        gate["evidence"] = ["missing.txt"]
        self.assertIn("prior phase evidence absent: missing.txt", phase_gate.check_packages(self.root, self.backlog, self.status, "P1"))
        self.backlog["work_packages"][0]["state"] = "planned"
        self.assertIn("package not verified: P0-01", phase_gate.check_packages(self.root, self.backlog, self.status, "P1"))

    def test_package_selection_does_not_check_other_phases_or_optional_work(self):
        self.backlog["work_packages"][1]["state"] = "planned"
        self.backlog["work_packages"].append({"id": "P0-99", "phase_id": "P0", "mandatory": False, "state": "planned"})
        self.assertEqual(phase_gate.check_packages(self.root, self.backlog, self.status, "P0"), [])

    def test_evidence_and_handoff_must_exist(self):
        item = self.backlog["work_packages"][0]
        for key, value in (("evidence", []), ("handoff", None)):
            saved = item[key]
            item[key] = value
            self.assertIn("missing evidence/handoff: P0-01", phase_gate.check_packages(self.root, self.backlog, self.status, "P0"))
            item[key] = saved
        for name in ("evidence.txt", "handoff.md"):
            (self.root / name).unlink()
            self.assertIn("evidence file absent: " + name, phase_gate.check_packages(self.root, self.backlog, self.status, "P0"))

    def main_args(self):
        (self.root / "report.json").write_text(json.dumps(self.report))
        (self.root / "docs/backlog.json").write_text(json.dumps(self.backlog))
        (self.root / "docs/status.json").write_text(json.dumps(self.status))
        return ["--root", str(self.root), "--phase", "P0", "--plan", str(self.plan_path),
                "--mutations", str(self.root / "report.json")]

    def test_main_status_and_report(self):
        output = self.root / "nested/deeper/gate.json"
        with contextlib.redirect_stdout(io.StringIO()) as captured:
            self.assertEqual(phase_gate.main(self.main_args() + ["--output", str(output)]), 0)
        self.assertEqual(json.loads(captured.getvalue()), json.loads(output.read_text()))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(phase_gate.main(self.main_args() + ["--output", str(output)]), 0)
        self.backlog["work_packages"][0]["state"] = "planned"
        with contextlib.redirect_stdout(io.StringIO()) as captured:
            self.assertEqual(phase_gate.main(self.main_args()), 1)
        self.assertIn("package not verified", captured.getvalue())
        args = self.main_args()
        args[args.index("--phase") + 1] = "P1"
        with contextlib.redirect_stdout(io.StringIO()) as captured:
            self.assertEqual(phase_gate.main(args), 1)
        self.assertIn("requested phase differs", captured.getvalue())

    def test_missing_cli_arguments_are_parser_errors(self):
        full = self.main_args()
        for missing in ("--phase", "--plan", "--mutations"):
            args = list(full)
            position = args.index(missing)
            del args[position:position + 2]
            with self.assertRaises(SystemExit) as stopped, contextlib.redirect_stderr(io.StringIO()):
                phase_gate.main(args)
            self.assertEqual(stopped.exception.code, 2)

    def test_main_fails_closed_for_bad_input(self):
        for name, content in (("report.json", "{}"), ("report.json", "{"),
                               ("report.json", "null"), ("subject.py", None)):
            args = self.main_args()
            path = self.root / name
            if content is None:
                path.unlink()
            else:
                path.write_text(content)
            with contextlib.redirect_stdout(io.StringIO()) as captured:
                self.assertEqual(phase_gate.main(args), 1)
            self.assertIn("malformed gate input", captured.getvalue())


if __name__ == "__main__":
    unittest.main()
