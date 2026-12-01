"""Exercise the implementation map and its reviewed JavaScript mutation points in Chrome."""
from __future__ import annotations

import argparse
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
PLAN_PATH = ROOT / "config/mutation-plan.P0-map-browser.json"
DEFAULT_CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
VIEWER_MARKER = "<script>\n(() => {"


class BrowserEvidence(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_result = False
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag == "pre" and ("id", "map-browser-evidence") in attrs:
            self.in_result = True

    def handle_endtag(self, tag):
        if tag == "pre":
            self.in_result = False

    def handle_data(self, data):
        if self.in_result:
            self.parts.append(data)


def observe(chrome: Path, markup: str, tests: str) -> dict:
    with tempfile.TemporaryDirectory(prefix="p0-map-chrome-") as scratch:
        folder = Path(scratch)
        document = folder / "map.html"
        document.write_text(
            "<!doctype html><meta charset='utf-8'>"
            "<script>window.mapViewerErrors = [];"
            "window.addEventListener('error', (event) => "
            "window.mapViewerErrors.push({name: event.error?.name ?? '', message: event.message}));</script>"
            + markup + '<pre id="map-browser-evidence"></pre><script>' + tests + "</script>",
            encoding="utf-8",
        )
        try:
            result = subprocess.run(
                [str(chrome), "--headless", "--no-first-run", "--disable-background-networking",
                 "--disable-sync", "--window-size=320,800", f"--user-data-dir={folder / 'profile'}",
                 "--dump-dom", document.as_uri()],
                capture_output=True, text=True, timeout=30, check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            return {"state": "infrastructure_error", "reason": type(exc).__name__}
    parser = BrowserEvidence()
    parser.feed(result.stdout)
    try:
        receipt = json.loads("".join(parser.parts))
    except (ValueError, TypeError):
        return {"state": "infrastructure_error", "exit_code": result.returncode, "stderr": result.stderr[-1000:]}
    if result.returncode != 0 or receipt["checks"] == 0:
        return {"state": "infrastructure_error", "exit_code": result.returncode, **receipt}
    if any(error["name"] == "SyntaxError" for error in receipt["viewerErrors"]):
        return {"state": "invalid", "exit_code": result.returncode, **receipt}
    if receipt["failures"]:
        return {"state": "failed", "exit_code": result.returncode, **receipt}
    if receipt["viewerErrors"]:
        return {"state": "infrastructure_error", "exit_code": result.returncode, **receipt}
    return {"state": "passed", "exit_code": result.returncode, **receipt}


def run(chrome: Path, include_mutants: bool) -> dict:
    plan_bytes = PLAN_PATH.read_bytes()
    plan = json.loads(plan_bytes)
    source = ROOT / plan["source"]
    tests = ROOT / plan["test"]
    source_bytes = source.read_bytes()
    test_bytes = tests.read_bytes()
    runner = Path(__file__).resolve()
    hashes = {
        str(path.relative_to(ROOT)): hashlib.sha256(content).hexdigest()
        for path, content in (
            (PLAN_PATH, plan_bytes), (source, source_bytes), (tests, test_bytes), (runner, runner.read_bytes()),
        )
    }
    version = subprocess.run([str(chrome), "--version"], capture_output=True, text=True,
                             timeout=10, check=True).stdout.strip()
    if version != plan["browser"]:
        raise ValueError("browser version differs from the reviewed component plan")
    markup = source_bytes.decode("utf-8")
    if markup.count(VIEWER_MARKER) != 1:
        raise ValueError("expected one implementation-map viewer")
    prefix, viewer = markup.split(VIEWER_MARKER, 1)
    fixture = test_bytes.decode("utf-8")
    mutations = plan["mutations"]
    if len({row["id"] for row in mutations}) != len(mutations):
        raise ValueError("duplicate browser mutation ID")
    for row in mutations:
        if viewer.count(row["original"]) != 1 or row["original"] == row["replacement"]:
            raise ValueError("ambiguous or missing browser mutation: " + row["id"])
    baseline = observe(chrome, markup, fixture)
    results = []
    if include_mutants and baseline["state"] == "passed":
        for row in mutations:
            changed = viewer.replace(row["original"], row["replacement"], 1)
            observed = observe(chrome, prefix + VIEWER_MARKER + changed, fixture)
            outcome = {"passed": "survived", "failed": "killed"}.get(observed["state"], observed["state"])
            results.append({"id": row["id"], "observed": observed, "state": outcome})
    return {"phase": plan["phase"], "operator_set": plan["operator_set"], "browser": version,
            "phase_scope_complete": False, "input_hashes": hashes, "baseline": baseline, "results": results}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chrome", type=Path, default=DEFAULT_CHROME)
    parser.add_argument("--mutations", action="store_true")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report = run(args.chrome, args.mutations)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(f'Browser baseline: {report["baseline"]["state"]}. Mutation results: {len(report["results"])}.')
    return int(report["baseline"]["state"] != "passed"
               or any(row["state"] not in {"killed", "survived"} for row in report["results"]))


if __name__ == "__main__":
    raise SystemExit(main())
