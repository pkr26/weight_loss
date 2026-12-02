"""Check the published implementation map and its output boundary."""

from __future__ import annotations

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
import render_implementation_map as renderer


class ImplementationMapTests(unittest.TestCase):
    SLOT = '<script type="application/json" id="weight-ios-map-data">{}</script>'

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.output = self.root / renderer.OUTPUT
        self.output.parent.mkdir()

    def render(self, data):
        with patch.object(renderer, "ROOT", self.root), patch.object(renderer, "build_data", return_value=data):
            with contextlib.redirect_stdout(io.StringIO()):
                renderer.main()

    def test_screen_ids_expand_closed_ranges_and_reject_mixed_prefixes(self):
        self.assertEqual(renderer.screen_ids("T01–T03, W01–02, S01"), ["T01", "T02", "T03", "W01", "W02", "S01"])
        with self.assertRaisesRegex(ValueError, "mixes groups"):
            renderer.screen_ids("T01–W03")

    def test_build_data_reconciles_phases_work_packages_and_security(self):
        status = json.loads(renderer.read("docs/status.json"))
        backlog = json.loads(renderer.read("docs/backlog.json"))
        data = renderer.build_data()
        states = {item["phase_id"]: item["state"] for item in status["phase_gates"]}
        self.assertEqual({item["id"]: item["state"] for item in data["phases"]}, states)
        self.assertEqual(data["activePhase"], status["active_phase"])
        self.assertEqual(set(data["packages"]), {item["id"] for item in backlog["work_packages"]})
        self.assertEqual(set(data["registry"]), {
            item["id"]
            for group in ("qa_cases", "security_cases", "security_controls")
            for item in backlog["verification_registry"][group]
        })
        self.assertTrue(data["screens"])

    def test_unmapped_screen_rejects_the_projection(self):
        audit = renderer.read("docs/implementation-map.md")
        product = renderer.read("docs/product-and-design.md") + "\n| T99 | Synthetic new screen |\n"
        with self.assertRaisesRegex(ValueError, "Review screen coverage:.*T99"):
            renderer.make_screen_map(audit, product)

    def test_inline_payload_round_trips_unicode_and_a_script_end_tag(self):
        prefix = f"<!-- {self.SLOT} is an example -->\n<main>Résumé</main>\n  "
        suffix = "\n<script>ordinary()</script>\n"
        self.output.write_text(prefix + self.SLOT.replace("{}", "{\n}\n") + suffix)
        data = {"summary": "Résumé </script>", "registry": {}}
        try:
            self.render(data)
        except ValueError as error:
            self.fail(f"The valid multiline map payload must render successfully. {error}")
        rendered = self.output.read_text()
        self.assertTrue(rendered.startswith(prefix))
        self.assertTrue(rendered.endswith(suffix))
        slot = rendered.removeprefix(prefix).removesuffix(suffix)
        self.assertEqual(slot.count("</script>"), 1)
        self.assertIn("Résumé", slot)
        payload = slot.split('id="weight-ios-map-data">', 1)[1].split("</script>", 1)[0]
        self.assertEqual(json.loads(payload), data)

    def test_missing_or_duplicate_payload_slots_preserve_existing_output(self):
        for original in (
            "<main>unchanged</main>",
            f"<!-- {self.SLOT} -->",
            self.SLOT * 2,
            '<script id="weight-ios-map-data" type="application/json">{}</script>' + self.SLOT,
            "<div ID='weight-ios-map-data'></div>" + self.SLOT,
            self.SLOT.removesuffix("</script>"),
            self.SLOT.removesuffix("</script>") + "<script>ordinary()</script>",
        ):
            with self.subTest(original=original):
                self.output.write_text(original)
                with self.assertRaisesRegex(ValueError, "one embedded JSON payload"):
                    self.render({"summary": "New map", "registry": {}})
                self.assertEqual(self.output.read_text(), original)

    def test_one_megabyte_output_is_rejected_without_writing(self):
        self.output.write_text(self.SLOT)
        empty = {"summary": "", "registry": {}}
        empty_size = len(self.SLOT.replace("{}", json.dumps(empty, separators=(",", ":"))).encode())
        oversized = {**empty, "summary": "x" * (1_000_000 - empty_size)}
        with self.assertRaisesRegex(ValueError, "fit within 1 MB"):
            self.render(oversized)
        self.assertEqual(self.output.read_text(), self.SLOT)

    def test_cli_publishes_map_in_a_separate_workspace(self):
        source = Path(renderer.__file__)
        script = self.root / "scripts" / source.name
        script.parent.mkdir()
        script.write_bytes(source.read_bytes())
        for relative in ("docs/backlog.json", "docs/status.json", "docs/implementation-map.md",
                         "docs/product-and-design.md", "docs/quality-and-testing.md", "docs/security-and-privacy.md"):
            target = self.root / relative
            target.parent.mkdir(exist_ok=True)
            target.write_bytes((source.parents[1] / relative).read_bytes())
        self.output.write_text(self.SLOT)
        result = subprocess.run([sys.executable, str(script)], cwd=self.root, capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, f"The map CLI must render the canonical source files. {result.stderr}")
        self.assertIn("QA and security registry entries", result.stdout)
        self.assertIn('"activePhase"', self.output.read_text())


if __name__ == "__main__":
    unittest.main()
