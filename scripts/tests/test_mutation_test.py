"""Test the tester using known killed/surviving mutants and isolated sources."""
import ast
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import mutation_test as mutation


class MutationRunnerTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.source = self.root / "subject.py"
        self.source.write_text("def allows(n):\n    return n > 0\n")
        self.test = self.root / "verify.py"
        self.test.write_text("from subject import allows\nassert not allows(0)\nassert allows(1)\n")
        self.group = {"source": "subject.py", "tests": ["verify.py"],
                      "command": [sys.executable, "verify.py"]}
        self.plan = {"phase": "P0", "groups": [self.group]}

    def test_sha256_is_of_actual_bytes(self):
        self.source.write_bytes(b"abc")
        self.assertEqual(mutation.digest(self.source),
                         "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")

    def test_plan_paths_sources_and_commands_are_validated_before_execution(self):
        mutation.validate_plan(self.root, self.plan)
        cases = [
            {"groups": {}},
            {"groups": [self.group, self.group]},
            {"groups": [self.group, {**self.group, "source": "./subject.py"}]},
            {"groups": [{**self.group, "command": "python3"}]},
            {"groups": [{**self.group, "tests": "verify.py"}]},
            {"groups": [{**self.group, "source": str(self.source)}]},
            {"groups": [{**self.group, "tests": ["../escape.py"]}]},
            {"groups": [{**self.group, "inputs": ["missing.json"]}]},
            {"groups": [{**self.group, "tests": []}]},
            {"groups": [{**self.group, "command": []}]},
            {"groups": [{**self.group, "command": [""]}]},
            {"groups": [{**self.group, "command": [1]}]},
            {"groups": [{**self.group, "source": "not-python.txt"}]},
            {"groups": [{**self.group, "source": "."}]},
        ]
        (self.root / "not-python.txt").write_text("fixture")
        for plan in cases:
            with self.subTest(plan=plan), self.assertRaises(ValueError):
                mutation.validate_plan(self.root, plan)
        with tempfile.TemporaryDirectory() as outside:
            external = Path(outside) / "external.py"
            external.write_text("False")
            (self.root / "link.py").symlink_to(external)
            with self.assertRaises(ValueError):
                mutation.execute(self.root, {"phase": "P0", "groups": [{**self.group, "source": "link.py"}]}, 5, 1)
        (self.root / "alias.py").symlink_to(self.source)
        with self.assertRaisesRegex(ValueError, "duplicate mutation source"):
            mutation.validate_plan(self.root, {"groups": [self.group, {**self.group, "source": "alias.py"}]})

    def test_each_operator_changes_one_occurrence_only(self):
        samples = ["a == b", "a != b", "a < b", "a <= b", "a > b", "a >= b",
                   "a in b", "a not in b", "a is b", "a is not b", "a and b",
                   "a or b", "a + b", "a - b", "a * b", "a / b", "not a", "True", "False"]
        for expression in samples:
            source = f"x = {expression}\ny = {expression}\n"
            mutants = mutation.candidates(source)
            self.assertEqual(len(mutants), 2, expression)
            tree = ast.parse(source)
            for candidate in mutants:
                changed = ast.parse(mutation.mutate(source, candidate))
                differences = [ast.dump(a) != ast.dump(b) for a, b in zip(tree.body, changed.body)]
                self.assertEqual(sum(differences), 1, expression)
                compile(changed, "fixture", "exec")

    def test_chained_comparison_has_one_mutant_per_slot(self):
        source = "x = 0 < a < 10"
        candidates = mutation.candidates(source)
        self.assertEqual([item["slot"] for item in candidates], [0, 1])
        values = [mutation.mutate(source, item) for item in candidates]
        self.assertIn("0 <= a < 10", values[0])
        self.assertIn("0 < a <= 10", values[1])
        self.assertEqual(mutation.candidates('x = 7\ny = "hello"'), [])
        self.assertEqual(mutation.candidates('x = a // b\ny = a ** b'), [])
        for value, opposite in ((True, "False"), (False, "True")):
            candidate = mutation.candidates(f"flag = {value}")[0]
            self.assertEqual(candidate["replacement"], opposite)
            self.assertEqual(candidate["line"], 1)
            self.assertEqual(mutation.mutate(f"flag = {value}", candidate), f"flag = {opposite}\n")

    def test_strict_threshold_and_invalid_counts(self):
        self.assertFalse(mutation.summary([])["passed"])
        cases = [(95, 5, False), (96, 4, True), (1, 0, True), (0, 1, False)]
        for killed, survived, passed in cases:
            rows = [{"state": "killed"}] * killed + [{"state": "survived"}] * survived
            metrics = mutation.summary(rows)
            self.assertEqual(metrics["passed"], passed)
            self.assertEqual(metrics["kill_rate"], killed / (killed + survived))
            self.assertEqual(metrics["total"], killed + survived)
            self.assertEqual(metrics["killed"], killed)
            self.assertEqual(metrics["survived"], survived)
            for state in ("timeout", "invalid", "infrastructure_error", "unknown"):
                result = mutation.summary(rows + [{"state": state}])
                self.assertFalse(result["passed"])
                self.assertFalse(result["complete"])
                self.assertEqual(result["killed"], killed)
                self.assertEqual(result["total"], killed + survived + 1)
                if state != "unknown":
                    self.assertEqual(result[state], 1)

    def test_subprocess_states_include_failure_timeout_and_signal(self):
        self.assertEqual(mutation.run_command([sys.executable, "-c", "print('ok')"], self.root, 5),
                         {"state": "passed", "exit_code": 0, "output_tail": "ok\n"})
        result = mutation.run_command([sys.executable, "-c", "raise SystemExit(2)"], self.root, 5)
        self.assertEqual(result["state"], "failed")
        self.assertEqual(result["exit_code"], 2)
        self.assertEqual(mutation.run_command(["/no/such/command"], self.root, 5),
                         {"state": "infrastructure_error"})
        with patch.object(mutation.subprocess, "run", side_effect=subprocess.TimeoutExpired("x", 1)):
            self.assertEqual(mutation.run_command(["x"], self.root, 1), {"state": "timeout"})
        completed = subprocess.CompletedProcess(["x"], -9, "", "")
        with patch.object(mutation.subprocess, "run", return_value=completed):
            self.assertEqual(mutation.run_command(["x"], self.root, 1)["state"], "infrastructure_error")
        result = mutation.run_command([sys.executable, "-c", "print('a'*3000)"], self.root, 5)
        self.assertEqual(len(result["output_tail"]), 2500)

    def test_known_kill_survivor_and_original_untouched(self):
        candidate = mutation.candidates(self.source.read_text())[0]
        original = self.source.read_bytes()
        result = mutation.evaluate(self.root, self.group, candidate, 5)
        self.assertEqual(result["state"], "killed")
        self.assertEqual(result["source"], "subject.py")
        self.assertEqual(self.source.read_bytes(), original)
        self.test.write_text("from subject import allows\nassert allows(1)\n")
        self.assertEqual(mutation.evaluate(self.root, self.group, candidate, 5)["state"], "survived")
        with patch.object(mutation, "mutate", return_value="if"):
            self.assertEqual(mutation.evaluate(self.root, self.group, candidate, 5)["state"], "invalid")
        for state in ("timeout", "infrastructure_error"):
            with patch.object(mutation, "run_command", return_value={"state": state}):
                self.assertEqual(mutation.evaluate(self.root, self.group, candidate, 5)["state"], state)

    def test_baseline_failure_aborts_and_empty_plan_fails(self):
        self.test.write_text("raise SystemExit(1)")
        report = mutation.execute(self.root, self.plan, 5, 1)
        self.assertFalse(report["summary"]["passed"])
        self.assertEqual(report["results"], [])
        self.assertEqual(report["baselines"][0]["state"], "failed")
        self.assertFalse(report["baselines_passed"])
        empty = mutation.execute(self.root, {"phase": "P0", "groups": []}, 5, 1)
        self.assertFalse(empty["summary"]["passed"])
        self.assertFalse(empty["baselines_passed"])

    def test_later_baseline_failure_does_not_pass_after_earlier_kills(self):
        (self.root / "second.py").write_text("x = 1 == 2")
        (self.root / "second_test.py").write_text("raise SystemExit(1)")
        (self.root / "third.py").write_text("x = 1 == 3")
        second = {"source": "second.py", "tests": ["second_test.py"], "command": [sys.executable, "second_test.py"]}
        third = {**second, "source": "third.py"}
        for groups in ([self.group, second], [self.group, second, third]):
            report = mutation.execute(self.root, {"phase": "P0", "groups": groups}, 5, 1)
            self.assertEqual(len(report["results"]), 1)
            self.assertEqual(report["results"][0]["state"], "killed")
            self.assertFalse(report["summary"]["passed"])
            self.assertFalse(report["baselines_passed"])
            self.assertEqual(len(report["baselines"]), 2)

    def test_execute_and_main_evidence(self):
        (self.root / "input.json").write_text('{"fixture": true}')
        self.group["inputs"] = ["input.json"]
        report = mutation.execute(self.root, self.plan, 5, 2)
        self.assertTrue(report["summary"]["passed"])
        self.assertEqual(report["source_hashes"], {"subject.py": mutation.digest(self.source)})
        self.assertEqual(report["test_hashes"], {"verify.py": mutation.digest(self.test)})
        self.assertEqual(report["input_hashes"], {"input.json": mutation.digest(self.root / "input.json")})
        self.assertEqual(report["baselines"][0]["command"], self.group["command"])
        plan_path = self.root / "plan.json"
        plan_path.write_text(json.dumps(self.plan))
        output = self.root / "report/deeper/out.json"
        args = ["--root", str(self.root), "--plan", str(plan_path), "--output", str(output), "--jobs", "1"]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(mutation.main(args), 0)
            self.assertEqual(mutation.main(args + ["--timeout", "1"]), 0)
        result = json.loads(output.read_text())
        self.assertEqual(result["plan_sha256"], mutation.digest(plan_path))
        self.assertEqual(result["phase"], "P0")
        self.test.write_text("raise SystemExit(1)")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(mutation.main(args), 1)
        for option in ("--jobs", "--timeout"):
            for value in ("0", "-1"):
                with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                    mutation.main(args + [option, value])

    def test_missing_cli_arguments_are_parser_errors(self):
        for args in ([], ["--plan", "plan.json"], ["--output", "out.json"]):
            with self.assertRaises(SystemExit) as stopped, contextlib.redirect_stderr(io.StringIO()):
                mutation.main(args)
            self.assertEqual(stopped.exception.code, 2)

    def test_clone_omits_caches_and_preserves_inputs(self):
        for name in (".git", "__pycache__", ".build", ".venv", "node_modules"):
            folder = self.root / name
            folder.mkdir()
            (folder / "omit").write_text("cache")
        with tempfile.TemporaryDirectory() as directory:
            clone = Path(directory) / "clone"
            mutation.clone(self.root, clone)
            self.assertEqual((clone / "subject.py").read_bytes(), self.source.read_bytes())
            for name in (".git", "__pycache__", ".build", ".venv", "node_modules"):
                self.assertFalse((clone / name).exists())


if __name__ == "__main__":
    unittest.main()
