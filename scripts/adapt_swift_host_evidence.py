#!/usr/bin/env python3
"""Normalize the reviewed P0 host-only Swift campaign for the mixed phase gate."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

from phase_gate import ROOT, check_swift, workspace_file

ARCHIVE = Path("evidence/P0-05-swift-mutation-repair")
RUN = "full-quality136"
NAVIGATION = Path("Prototypes/Navigation")
PROFILE = "swift-assertion-v1"
# Provenance files from the reviewed repository archive. The review also pins
# the raw and strict reports; the strict report pins every receipt and log.
ARCHIVE_FINGERPRINTS = {
    f"{RUN}.independent-root-review.json": "d917a6fd9a6aa897697beb429b4fa27b0904e51ab98357a4305a78a56e463881",
    f"{RUN}.scope.json": "eae232804615f391ab81849db6013fe97d8ce14667e852de637b321b3abb724b",
    "quality136-qualification/source-freeze.json": "fb51af926e3254c5948e318ec184f1d7e2054df192c1931b16123c5e4e066ea1",
    f"{RUN}.run.json": "093a48f00b78aedc992dd5f29ea265d6266cd010c1728d2af6527a9764d92467",
    f"{RUN}.muter.conf.yml": "1851ad2c062e94fcb61019483d4841bf8aa915276b522eb26a00ffd9ae17adec",
}


def fingerprint(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def encode(value: dict) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def normalized_evidence(root: Path) -> tuple[dict, dict]:
    fingerprints = {}

    def capture(path: Path, expected: str | None = None) -> bytes:
        name = path.as_posix()
        data = workspace_file(root, name).read_bytes()
        actual = fingerprint(data)
        if expected is not None and actual != expected:
            raise ValueError(f"evidence digest differs: {path}")
        fingerprints[name] = actual
        return data

    archived = {name: capture(ARCHIVE / name, expected)
                for name, expected in ARCHIVE_FINGERPRINTS.items()}
    review = json.loads(archived[f"{RUN}.independent-root-review.json"])
    if review["state"] != "passed_for_frozen_supported_operator_host_component_only":
        raise ValueError("independent review did not approve the archived host component")
    strict = json.loads(capture(ARCHIVE / f"{RUN}.strict.json", review["strict_report_sha256"]))
    capture(ARCHIVE / f"{RUN}.raw.json", review["raw_report_sha256"])
    scope = json.loads(archived[f"{RUN}.scope.json"])
    freeze = json.loads(archived["quality136-qualification/source-freeze.json"])
    if (strict["phase_gate_passed"] is not False or review["whole_phase_accepted"] is not False
            or strict["declared_emitted_reported_logged_receipted_ids_match"] is not True
            or not scope["all_four_default_operators"]
            or any(item["source_or_operator_exclusions"] for item in (scope, strict))):
        raise ValueError("archive does not match the reviewed host-only scope")

    source_names = {(NAVIGATION / path).as_posix() for path in scope["source_paths"]}
    sources = freeze["compiled_model_persistence_source_sha256"]
    tests = freeze["compiled_cli_check_input_sha256"]
    package = freeze["package_wrapper_sha256"]
    frozen = sources | tests | package
    if (source_names != sources.keys() or not sources or not tests or not package
            or len(frozen) != len(sources) + len(tests) + len(package)
            or strict["frozen_repository_inputs_preserved"] != dict.fromkeys(frozen, True)):
        raise ValueError("source freeze differs from the reviewed campaign")
    declared_harness = {(NAVIGATION / path).as_posix(): digest
                        for path, digest in scope["unchanged_check_package_sha256"].items()}
    if declared_harness != tests | package:
        raise ValueError("harness freeze differs from the reviewed campaign")
    source_by_filename = {Path(path).name: path for path in sources}
    if len(source_by_filename) != len(sources):
        raise ValueError("ambiguous archived Swift source filename")
    for path, expected in frozen.items():
        capture(Path(path), expected)

    before, after = strict["before_baseline"], strict["after_baseline"]
    for moment, baseline in (("before", before), ("after", after)):
        if type(baseline["exit_code"]) is not int or baseline["exit_code"] != 0:
            raise ValueError("unmodified baseline failed")
        capture(ARCHIVE / f"{RUN}.{moment}-baseline.txt", baseline["output_sha256"])
    if (before["summary"] != scope["expected_baseline"]
            or before["summary"][-1] != "0" or before["timed_out"] is not False
            or before["ambiguous_fixture_error"] is not False
            or before["output_sha256"] != after["output_sha256"]):
        raise ValueError("archived baseline is incomplete or changed")

    expected = scope["expected_ids"]
    actual = [row["id"] for row in strict["mutants"]]
    if (not expected or len(set(expected)) != len(expected) or len(set(actual)) != len(actual)
            or set(expected) != set(actual) or len(actual) != strict["eligible_total"]
            or len(actual) != review["eligible"]):
        raise ValueError("archived mutant inventory is incomplete or duplicated")

    results = []
    for row in strict["mutants"]:
        identifier = row["id"]
        if not re.fullmatch(r"[A-Za-z0-9_]+", identifier):
            raise ValueError("invalid archived mutant identifier")
        receipt_path = ARCHIVE / f"{RUN}.receipts" / (identifier + ".json")
        receipt = json.loads(capture(receipt_path, row["receipt_sha256"]))
        capture(ARCHIVE / f"{RUN}.logs" / (identifier + ".log"), row["log_sha256"])
        state = row["strict_classification"]
        assertion_count = row["assertion_failures"]
        if (receipt["activation_key"] != identifier or receipt["activation_value"] != "YES"
                or receipt["binary_sha256"] != strict["same_compiled_binary_sha256"]
                or receipt["binary_sha256_after_execution"] != receipt["binary_sha256"]
                or receipt["binary_unchanged_after_execution"] is not True
                or receipt["output_sha256"] != row["log_sha256"]
                or receipt["strict_classification"] != state
                or receipt["ambiguous_fixture_error"] is not False or row["ambiguous_fixture_error"] is not False
                or receipt["timed_out"] is not False or row["timed_out"] is not False
                or receipt["exit_code"] != row["exit_code"]
                or receipt["assertion_failure_lines"] != assertion_count):
            raise ValueError(f"archived mutation receipt differs: {identifier}")
        if not ((state == "assertion_killed" and row["exit_code"] == 1 and assertion_count > 0)
                or (state == "survived" and row["exit_code"] == 0 and assertion_count == 0)):
            raise ValueError(f"archive contains a non-behavioral outcome: {identifier}")
        results.append({"source": source_by_filename[row["source"]], "id": identifier, "state": state})
    results.sort(key=lambda row: (row["source"], row["id"]))
    killed = sum(row["state"] == "assertion_killed" for row in results)
    if killed != review["assertion_killed"] or len(results) - killed != review["survived"]:
        raise ValueError("archived result totals differ from independent review")

    inventory = dict(phase="P0", phase_scope_complete=False, operator_set=PROFILE,
                     tool_version=strict["tool_version"], sources=sorted(sources), tests=sorted(tests),
                     inputs=sorted(set(fingerprints) - set(sources) - set(tests)),
                     input_hashes=fingerprints,
                     inventory=[{"source": row["source"], "id": row["id"]} for row in results])
    report = dict(phase="P0", operator_set=PROFILE, tool_version=strict["tool_version"],
                  baseline="passed", input_hashes=fingerprints, results=results,
                  plan_sha256=fingerprint(encode(inventory)))
    return inventory, report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        inventory, report = normalized_evidence(args.root)
        args.output.mkdir(parents=True, exist_ok=True)
        inventory_path = args.output / "swift-inventory.json"
        inventory_path.write_bytes(encode(inventory))
        errors = check_swift(args.root, inventory, report, inventory_path)
        if errors:
            raise ValueError("; ".join(errors))
        (args.output / "swift-report.json").write_bytes(encode(report))
    except (OSError, KeyError, ValueError, TypeError) as exc:
        print(f"Swift host evidence rejected: {exc}", file=sys.stderr)
        return 1
    print(f"Validated {len(report['results'])} archived Swift outcomes as host-component evidence.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
