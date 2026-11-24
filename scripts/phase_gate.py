#!/usr/bin/env python3
"""Read-only phase barrier: verified acceptance plus fresh tests and >95% mutations."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from mutation_test import candidates, digest, summary, validate_plan

ROOT = Path(__file__).resolve().parents[1]


def check_mutations(root: Path, plan: dict, report: dict, plan_path: Path) -> list[str]:
    validate_plan(root, plan)
    errors = []
    if plan.get("phase_scope_complete") is not True:
        errors.append("mutation plan does not cover complete phase scope")
    if report["schema_version"] != 1 or report["operator_set"] != "python-ast-v1":
        errors.append("unsupported mutation report version/operator set")
    if report["phase"] != plan["phase"]:
        errors.append("mutation phase differs")
    if report["plan_sha256"] != digest(plan_path):
        errors.append("mutation plan changed")
    expected_sources = {group["source"] for group in plan["groups"]}
    expected_tests = {test for group in plan["groups"] for test in group["tests"]}
    expected_inputs = {path for group in plan["groups"] for path in group.get("inputs", [])}
    if not expected_sources or set(report["source_hashes"]) != expected_sources:
        errors.append("mutation source coverage differs or is empty")
    if not expected_tests or set(report["test_hashes"]) != expected_tests:
        errors.append("mutation test coverage differs or is empty")
    if set(report["input_hashes"]) != expected_inputs:
        errors.append("mutation dependency inputs differ")
    for category, expected_paths in (("source_hashes", expected_sources),
                                     ("test_hashes", expected_tests),
                                     ("input_hashes", expected_inputs)):
        for relative in expected_paths:
            if digest(root / relative) != report[category].get(relative):
                errors.append("stale mutation input: " + relative)
    expected_baselines = [group["source"] for group in plan["groups"]]
    if [item["source"] for item in report["baselines"]] != expected_baselines:
        errors.append("missing or duplicate test baseline")
    if any(item["state"] != "passed" for item in report["baselines"]):
        errors.append("baseline tests failed")
    if any(type(item["exit_code"]) is not int or item["exit_code"] != 0
           for item in report["baselines"]):
        errors.append("baseline exit code contradicts test result")
    for group, baseline in zip(plan["groups"], report["baselines"]):
        if baseline["command"] != group["command"]:
            errors.append("baseline test command differs")
    expected = {(group["source"], item["index"], item.get("slot"), item["operator"], item["replacement"])
                for group in plan["groups"]
                for item in candidates((root / group["source"]).read_text())}
    actual = [(item["source"], item["index"], item.get("slot"), item["operator"], item["replacement"])
              for item in report["results"]]
    if set(actual) != expected or len(actual) != len(expected):
        errors.append("missing, duplicate or unexpected mutant")
    for item in report["results"]:
        code = item.get("exit_code")
        valid_code = type(code) is int and ((item["state"] == "killed" and code > 0)
                                          or (item["state"] == "survived" and code == 0))
        if not valid_code:
            errors.append("mutant exit code contradicts result")
            break
    metrics = summary(report["results"])
    if not metrics["passed"]:
        errors.append("complete mutation kill rate must be strictly greater than 95%")
    return errors


def check_packages(root: Path, backlog: dict, status: dict, phase: str) -> list[str]:
    phases = [item["id"] for item in backlog["phases"]]
    if phase not in phases:
        return ["unknown phase"]
    errors = []
    earlier = phases[:phases.index(phase)]
    gates = {item["phase_id"]: item for item in status["phase_gates"]}
    for prior in earlier:
        if gates[prior]["state"] != "passed":
            errors.append("prior phase has not passed: " + prior)
        if not gates[prior]["reviewer"] or not gates[prior]["evidence"]:
            errors.append("prior phase lacks review/evidence: " + prior)
        for relative in gates[prior]["evidence"]:
            if not (root / relative).is_file():
                errors.append("prior phase evidence absent: " + relative)
    for selected in earlier + [phase]:
        required = {item["id"] for item in backlog["work_packages"]
                    if item["phase_id"] == selected and item["mandatory"]}
        if set(gates[selected]["required_work_packages"]) != required:
            errors.append("phase required package list differs: " + selected)
    packages = [item for item in backlog["work_packages"]
                if item["phase_id"] in earlier + [phase] and item["mandatory"]]
    if not any(item["phase_id"] == phase for item in packages):
        errors.append("phase has no mandatory packages")
    for item in packages:
        if item["state"] != "verified":
            errors.append("package not verified: " + item["id"])
        if not item["evidence"] or not item["handoff"]:
            errors.append("missing evidence/handoff: " + item["id"])
        paths = item["evidence"] + ([item["handoff"]] if item["handoff"] else [])
        for relative in paths:
            if not (root / relative).is_file():
                errors.append("evidence file absent: " + relative)
    return errors


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", required=True)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--mutations", type=Path, required=True)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        plan = json.loads(args.plan.read_text())
        report = json.loads(args.mutations.read_text())
        errors = check_mutations(args.root, plan, report, args.plan)
        if plan["phase"] != args.phase:
            errors.append("requested phase differs from mutation plan")
        backlog = json.loads((args.root / "docs/backlog.json").read_text())
        status = json.loads((args.root / "docs/status.json").read_text())
        errors += check_packages(args.root, backlog, status, args.phase)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        errors = ["missing or malformed gate input: " + type(exc).__name__]
    result = {"phase": args.phase, "passed": not errors, "blockers": errors}
    encoded = json.dumps(result, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(encoded)
    print(encoded, end="")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
