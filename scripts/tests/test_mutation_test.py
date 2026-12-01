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

from cli_subject import CLIEntrypointChecks, load_cli_subject

mutation = load_cli_subject("mutation_test")


class MutationRunnerEntrypointTests(CLIEntrypointChecks, unittest.TestCase):
    module_name = "mutation_test"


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
            {"groups": [{**self.group, "inputs": "verify.py"}]},
            {"groups": [{**self.group, "input_globs": "*.py"}]},
            {"groups": [{**self.group, "input_globs": [False]}]},
            {"groups": [{**self.group, "input_globs": [""]}]},
            {"groups": [{**self.group, "input_globs": ["../*.py"]}]},
            {"groups": [{**self.group, "input_globs": [str(self.root / "*.py")]}]},
            {"groups": [{**self.group, "input_globs": ["missing/**/*.md"]}]},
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
            with self.assertRaises(ValueError):
                mutation.validate_plan(self.root, {"groups": [{**self.group, "input_globs": ["link.*"]}]})
        (self.root / "alias.py").symlink_to(self.source)
        with self.assertRaisesRegex(ValueError, "duplicate mutation source"):
            mutation.validate_plan(self.root, {"groups": [self.group, {**self.group, "source": "alias.py"}]})

    def test_execute_hashes_all_nested_input_glob_matches(self):
        nested = self.root / "docs/nested"
        nested.mkdir(parents=True)
        (self.root / "docs/first.md").write_text("first")
        (nested / "second.md").write_text("second")
        (nested / "unread.json").write_text("{}")
        self.group["inputs"] = ["docs/first.md"]
        self.group["input_globs"] = ["docs/**/*.md"]
        report = mutation.execute(self.root, self.plan, 5, 1)
        self.assertEqual(report["input_hashes"], {
            name: mutation.digest(self.root / name)
            for name in ("docs/first.md", "docs/nested/second.md")
        })

    def test_glob_items_require_nonempty_strings(self):
        for value in ("", 17):
            with self.subTest(value=value):
                self.group["input_globs"] = [value]
                with self.assertRaisesRegex(ValueError, "input globs must be nonempty strings"):
                    mutation.validate_plan(self.root, self.plan)

    def test_globs_reject_absolute_paths_and_parent_traversal(self):
        for pattern in (str(self.root / "*.py"), "../*.py"):
            with self.subTest(pattern=pattern):
                self.group["input_globs"] = [pattern]
                with self.assertRaisesRegex(ValueError, "input globs must stay in the workspace"):
                    mutation.validate_plan(self.root, self.plan)

    def test_glob_rejects_directory_symlinks_before_copying_the_tree(self):
        docs = self.root / "docs"
        docs.mkdir()
        (docs / "checked.md").write_text("included")
        internal = self.root / "internal"
        internal.mkdir()
        (internal / "unchecked.md").write_text("excluded")
        with tempfile.TemporaryDirectory() as external:
            alias = docs / "alias"
            for destination in (internal, Path(external)):
                (destination / "other.md").write_text("excluded")
                alias.symlink_to(destination, target_is_directory=True)
                for pattern in ("docs/**/*.md", "docs/alias/**/*.md"):
                    with self.subTest(destination=destination, pattern=pattern):
                        self.group["input_globs"] = [pattern]
                        with patch.object(mutation, "clone") as clone:
                            with self.assertRaisesRegex(ValueError, "symlinked directory"):
                                mutation.execute(self.root, self.plan, 5, 1)
                            clone.assert_not_called()
                alias.unlink()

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

    def test_unittest_import_abort_is_not_a_kill(self):
        self.source.write_text(
            "if __name__ == '__main__':\n    raise SystemExit(2)\n"
        )
        self.test.write_text(
            "import atexit\n"
            "import unittest\n"
            "atexit.register(lambda: print('x' * 3000))\n"
            "import subject\n"
            "class Probe(unittest.TestCase):\n"
            "    def test_loaded(self):\n"
            "        self.assertIsNotNone(subject)\n"
        )
        self.group["command"] = [sys.executable, "-m", "unittest", "discover", "-p", "verify.py"]
        report = mutation.execute(self.root, self.plan, 5, 1)
        self.assertTrue(report["baselines_passed"])
        outcome, = report["results"]
        self.assertEqual(outcome["state"], "infrastructure_error")
        self.assertEqual(outcome["unittest"]["ran"], 1)
        self.assertTrue(outcome["unittest"]["fixture_failure"])
        self.assertNotIn("_FailedTest", outcome["output_tail"])
        self.assertEqual(report["summary"]["killed"], 0)

    def test_unittest_empty_skipped_or_fixture_failure_is_incomplete(self):
        command = [sys.executable, "-m", "unittest", "verify"]
        cases = (
            ("pass\n", 0),
            ("import unittest\n"
             "class Probe(unittest.TestCase):\n"
             "    @unittest.skip('fixture not available')\n"
             "    def test_fixture(self):\n"
             "        pass\n", 0),
            ("import unittest\n"
             "class Probe(unittest.TestCase):\n"
             "    @classmethod\n"
             "    def tearDownClass(cls):\n"
             "        raise OSError('fixture cleanup failed')\n"
             "    def test_behavior(self):\n"
             "        pass\n", 1),
        )
        for code, exit_code in cases:
            with self.subTest(exit_code=exit_code):
                self.test.write_text(code)
                result = mutation.run_command(command, self.root, 5)
                self.assertEqual(result["exit_code"], exit_code)
                self.assertEqual(result["state"], "infrastructure_error")

    def test_unittest_behavioral_failures_and_errors_remain_kills(self):
        self.group["command"] = [sys.executable, "-m", "unittest", "verify"]
        candidate, = mutation.candidates(self.source.read_text())
        for body in (
            "self.assertFalse(allows(0))",
            "if allows(0):\n            raise TypeError('invalid result')",
            "with self.subTest(boundary=0):\n            self.assertFalse(allows(0))",
            "with self.subTest(boundary=1):\n            self.skipTest('optional check')\n"
            "        with self.subTest(boundary=0):\n            self.assertFalse(allows(0))",
        ):
            with self.subTest(body=body):
                self.test.write_text(
                    "import unittest\n"
                    "from subject import allows\n"
                    "class Probe(unittest.TestCase):\n"
                    "    def test_boundary(self):\n"
                    f"        {body}\n"
                )
                baseline = mutation.run_command(self.group["command"], self.root, 5)
                self.assertEqual(baseline["state"], "passed")
                outcome = mutation.evaluate(self.root, self.group, candidate, 5)
                self.assertEqual(outcome["state"], "killed")
                self.assertEqual(outcome["unittest"], {
                    "ran": 1, "skipped": 0, "summary": "FAILED", "fixture_failure": False,
                })

    def test_unittest_per_test_fixtures_are_not_behavioral_outcomes(self):
        command = [sys.executable, "-m", "unittest", "verify"]
        for hook, body in (
            ("setUp", "raise OSError('setup failed')"),
            ("setUp", "self.fail('setup assertion failed')"),
            ("setUp", "with self.subTest(fixture=True):\n            self.fail('fixture failed')"),
            ("tearDown", "raise OSError('teardown failed')"),
            ("setUp", "self.addCleanup(self.fail, 'cleanup failed')"),
        ):
            with self.subTest(hook=hook, body=body):
                self.test.write_text(
                    "import unittest\n"
                    "class Probe(unittest.TestCase):\n"
                    f"    def {hook}(self):\n"
                    f"        {body}\n"
                    "    def test_behavior(self):\n"
                    "        pass\n"
                )
                outcome = mutation.run_command(command, self.root, 5)
                self.assertEqual(outcome["state"], "infrastructure_error")
                self.assertTrue(outcome["unittest"]["fixture_failure"])

    def test_unittest_partial_fixture_skip_is_incomplete(self):
        self.test.write_text(
            "import unittest\n"
            "class MissingFixture(unittest.TestCase):\n"
            "    @classmethod\n"
            "    def setUpClass(cls):\n"
            "        raise unittest.SkipTest('required fixture unavailable')\n"
            "    def test_skipped(self):\n"
            "        pass\n"
            "class Other(unittest.TestCase):\n"
            "    def test_pass(self):\n"
            "        pass\n"
            "    def test_fail(self):\n"
            "        self.fail('behavior fails')\n"
        )
        result = mutation.run_command([sys.executable, "-m", "unittest", "verify"], self.root, 5)
        self.assertEqual(result["state"], "infrastructure_error")
        self.assertTrue(result["unittest"]["fixture_failure"])
        self.assertEqual(result["unittest"]["ran"], 2)

    def test_unittest_mutant_cannot_change_executed_test_count(self):
        self.source.write_text("available = True\n")
        self.test.write_text(
            "import unittest\n"
            "from subject import available\n"
            "class Probe(unittest.TestCase):\n"
            "    @unittest.skipUnless(available, 'fixture unavailable')\n"
            "    def test_skippable(self):\n"
            "        pass\n"
            "    def test_always_runs(self):\n"
            "        pass\n"
        )
        self.group["command"] = [sys.executable, "-m", "unittest", "verify"]
        report = mutation.execute(self.root, self.plan, 5, 1)
        self.assertTrue(report["baselines_passed"])
        outcome, = report["results"]
        self.assertEqual(outcome["unittest"]["skipped"], 1)
        self.assertEqual(outcome["state"], "infrastructure_error")
        self.assertFalse(report["summary"]["complete"])

    def test_unittest_admits_survivor_when_the_suite_runs_unchanged(self):
        self.source.write_text("available = True\n")
        self.test.write_text(
            "import unittest\n"
            "from subject import available\n"
            "class Probe(unittest.TestCase):\n"
            "    def test_import(self):\n"
            "        self.assertIsInstance(available, bool)\n"
        )
        self.group["command"] = [sys.executable, "-m", "unittest", "verify"]
        report = mutation.execute(self.root, self.plan, 5, 1)
        outcome, = report["results"]
        self.assertEqual(outcome["state"], "survived")
        self.assertEqual(outcome["unittest"]["ran"], 1)
        self.assertEqual(outcome["unittest"], report["baselines"][0]["unittest"])
        self.assertTrue(report["summary"]["complete"])

    def test_unittest_rejects_mutant_that_removes_a_test_without_skipping_it(self):
        self.source.write_text("available = True\n")
        self.test.write_text(
            "import unittest\n"
            "from subject import available\n"
            "class Probe(unittest.TestCase):\n"
            "    def test_always_runs(self):\n"
            "        pass\n"
            "    if available:\n"
            "        def test_conditional(self):\n"
            "            pass\n"
        )
        self.group["command"] = [sys.executable, "-m", "unittest", "verify"]
        report = mutation.execute(self.root, self.plan, 5, 1)
        baseline, = report["baselines"]
        outcome, = report["results"]
        self.assertEqual((baseline["unittest"]["ran"], outcome["unittest"]["ran"]), (2, 1))
        self.assertEqual((baseline["unittest"]["skipped"], outcome["unittest"]["skipped"]), (0, 0))
        self.assertEqual(outcome["state"], "infrastructure_error")
        self.assertFalse(report["summary"]["complete"])

    def test_unittest_observer_comes_from_selected_root(self):
        observer = self.root / mutation.UNITTEST_OBSERVER
        observer.parent.mkdir()
        observer.write_text("raise SystemExit(11)\n")
        self.group.update(command=[sys.executable, "-m", "unittest", "verify"],
                          inputs=[mutation.UNITTEST_OBSERVER.as_posix()])
        report = mutation.execute(self.root, self.plan, 5, 1)
        self.assertFalse(report["baselines_passed"])
        self.assertEqual(report["baselines"][0]["exit_code"], 11)
        self.assertEqual(report["input_hashes"], {mutation.UNITTEST_OBSERVER.as_posix(): mutation.digest(observer)})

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
