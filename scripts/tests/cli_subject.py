"""Keep unit discovery available while testing a CLI's import boundary explicitly."""
import contextlib
import importlib.util
import io
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1]


def load_cli_subject(name):
    if name in sys.modules:
        return sys.modules[name]
    subject = SCRIPTS / (name + ".py")
    spec = importlib.util.spec_from_file_location(name, subject)
    module = importlib.util.module_from_spec(spec)
    output = io.StringIO()
    with patch.object(sys, "argv", [str(subject), "--unrecognized-import-probe"]), \
            contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
        try:
            spec.loader.exec_module(module)
        except SystemExit as error:
            # Its definitions remain usable if it incorrectly called main after defining them.
            if error.code != 2 or not callable(getattr(module, "main", None)):
                raise
    sys.modules[name] = module
    return module


class CLIEntrypointChecks:
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        import_probe = (
            "import importlib, sys; "
            "importlib.import_module(sys.argv.pop(1)); "
            "print('imported')"
        )
        cls.imported = cls.run_probe([
            sys.executable, "-c", import_probe, cls.module_name,
            "--unrecognized-import-probe",
        ])
        cls.invoked = cls.run_probe([
            sys.executable, str(SCRIPTS / (cls.module_name + ".py")), "--help",
        ])

    @staticmethod
    def run_probe(command):
        # Launch, timeout and signal failures are fixture errors for mutation evidence.
        result = subprocess.run(
            command, cwd=SCRIPTS, capture_output=True, text=True, timeout=10, check=False,
        )
        if result.returncode < 0:
            raise RuntimeError(f"CLI fixture terminated by signal {-result.returncode}")
        return result

    def test_library_import_ignores_cli_arguments(self):
        self.assertEqual(self.imported.returncode, 0, self.imported.stderr)
        self.assertEqual(self.imported.stdout, "imported\n")
        self.assertEqual(self.imported.stderr, "")

    def test_cli_entrypoint_reports_help(self):
        self.assertEqual(self.invoked.returncode, 0, self.invoked.stderr)
        self.assertIn("usage:", self.invoked.stdout)
