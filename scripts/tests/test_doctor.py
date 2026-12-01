"""P0-05: version locks fail closed; probes never install or change tools."""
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

doctor = load_cli_subject("doctor")


class DoctorEntrypointTests(CLIEntrypointChecks, unittest.TestCase):
    module_name = "doctor"


class DoctorTests(unittest.TestCase):

    def setUp(self):
        self.spec = {"id": "fixture", "command": ["fixture", "--version"], "expected": "1.2.3"}
        self.observed = {"exit_code": 0, "output": "1.2.3"}
        self.config = {"tools": [self.spec], "unresolved_locks": []}

    def test_exact_version_passes(self):
        self.assertEqual(doctor.inspect_tool(self.spec, self.observed),
                         {**self.spec, **self.observed, "state": "passed"})
        self.assertTrue(doctor.check(self.config, [self.observed])["passed"])

    def test_partial_version_is_not_a_pin(self):
        for value in ("1.2.30", "prefix 1.2.3", "1.2.3 suffix", "", "2.0"):
            with self.subTest(value=value):
                result = doctor.inspect_tool(self.spec, {"exit_code": 0, "output": value})
                self.assertEqual(result["state"], "version_mismatch")

    def test_absent_pin_never_passes(self):
        for expected in (None, ""):
            self.assertEqual(doctor.inspect_tool({**self.spec, "expected": expected},
                                                self.observed)["state"], "unpinned")

    def test_failed_probe_precedes_version_and_pin_checks(self):
        for code in (None, 1, -9):
            for expected in (None, "1.2.3"):
                self.assertEqual(doctor.inspect_tool({**self.spec, "expected": expected},
                    {**self.observed, "exit_code": code})["state"], "unavailable")

    def test_empty_partial_and_unresolved_environment_fail(self):
        self.assertFalse(doctor.check({"tools": [], "unresolved_locks": []}, [])["passed"])
        self.assertFalse(doctor.check({**self.config, "unresolved_locks": ["CI"]},
                                      [self.observed])["passed"])
        self.assertFalse(doctor.check(self.config, [{**self.observed, "exit_code": 2}])["passed"])
        mixed = {"tools": [self.spec, {**self.spec, "id": "second"}], "unresolved_locks": []}
        self.assertFalse(doctor.check(mixed, [self.observed, {**self.observed, "output": "2"}])["passed"])
        with self.assertRaisesRegex(ValueError, "one observation"):
            doctor.check(self.config, [])
        with self.assertRaises(ValueError):
            doctor.check(self.config, [self.observed, self.observed])

    def test_real_safe_probe_and_output_limit(self):
        result = doctor.probe([sys.executable, "-c", "print('fixture')"])
        self.assertEqual(result, {"exit_code": 0, "output": "fixture"})
        result = doctor.probe([sys.executable, "-c", "print('a'*3000)"])
        self.assertEqual(len(result["output"]), 2048)
        result = doctor.probe([sys.executable, "-c", "raise SystemExit(7)"])
        self.assertEqual(result, {"exit_code": 7, "output": ""})

    def test_probe_failure_categories(self):
        cases = [(FileNotFoundError(), "tool_not_found"),
                 (subprocess.TimeoutExpired("tool", 20), "probe_timed_out"),
                 (OSError(), "probe_unavailable")]
        for error, code in cases:
            with patch.object(doctor.subprocess, "run", side_effect=error):
                self.assertEqual(doctor.probe(["tool"]), {"exit_code": None, "output": code})

    def test_main_persists_report_and_returns_actual_status(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = root / "config.json"
            config.write_text(json.dumps(self.config))
            output = root / "nested/deeper/report.json"
            for observation, expected in [(self.observed, 0),
                                           ({**self.observed, "exit_code": 1}, 1)]:
                with patch.object(doctor, "probe", return_value=observation), contextlib.redirect_stdout(io.StringIO()) as captured:
                    self.assertEqual(doctor.main(["--config", str(config), "--output", str(output)]), expected)
                self.assertEqual(json.loads(captured.getvalue()), json.loads(output.read_text()))
                self.assertEqual(json.loads(output.read_text())["scope"], "toolchain_only")
            with patch.object(doctor, "probe", return_value=self.observed), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(doctor.main(["--config", str(config)]), 0)

    def test_main_rejects_missing_malformed_or_incomplete_config(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / "config.json"
            for payload in (None, "{", "{}", '{"tools": null}'):
                if payload is not None:
                    config.write_text(payload)
                with contextlib.redirect_stderr(io.StringIO()) as captured:
                    self.assertEqual(doctor.main(["--config", str(config)]), 2)
                self.assertIn("invalid tool configuration", captured.getvalue())


if __name__ == "__main__":
    unittest.main()
