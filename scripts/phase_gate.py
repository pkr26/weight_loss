#!/usr/bin/env python3
"""Read-only phase barrier: verified acceptance plus fresh tests and >95% mutations."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from mutation_test import (candidates, completed_unittest, digest, input_paths, same_unittest_counts,
                           summary, uses_unittest, validate_plan)

ROOT = Path(__file__).resolve().parents[1]


def check_mutations(root: Path, plan: dict, report: dict, plan_path: Path, *,
                    component: bool = False) -> list[str]:
    validate_plan(root, plan)
    errors = []
    if not component and plan.get("phase_scope_complete") is not True:
        errors.append("mutation plan does not cover complete phase scope")
    if report["schema_version"] != 1 or report["operator_set"] != "python-ast-v1":
        errors.append("unsupported mutation report version/operator set")
    if report["phase"] != plan["phase"]:
        errors.append("mutation phase differs")
    if report["plan_sha256"] != digest(plan_path):
        errors.append("mutation plan changed")
    expected_sources = {group["source"] for group in plan["groups"]}
    expected_tests = {test for group in plan["groups"] for test in group["tests"]}
    expected_inputs = {path for group in plan["groups"] for path in input_paths(root, group)}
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
    unittest_baselines = {}
    for group, baseline in zip(plan["groups"], report["baselines"]):
        if baseline["command"] != group["command"]:
            errors.append("baseline test command differs")
        if uses_unittest(group["command"]):
            receipt = baseline.get("unittest")
            if completed_unittest(receipt, 0):
                unittest_baselines[group["source"]] = receipt
            else:
                errors.append("unittest baseline lacks completed test evidence: " + group["source"])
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
        baseline = unittest_baselines.get(item["source"])
        if baseline:
            receipt = item.get("unittest")
            if not completed_unittest(receipt, code) or not same_unittest_counts(baseline, receipt):
                errors.append("unittest mutant lacks completed test evidence: " + item["source"])
                break
    if not component and not summary(report["results"])["passed"]:
        errors.append("complete mutation kill rate must be strictly greater than 95%")
    return errors


def workspace_file(root: Path, name: str) -> Path:
    path = Path(name)
    resolved = (root / path).resolve()
    if path.is_absolute() or ".." in path.parts or not resolved.is_relative_to(root.resolve()):
        raise ValueError("mutation evidence path must stay in the workspace")
    if not resolved.is_file():
        raise ValueError("mutation evidence requires a regular file")
    return resolved


def check_swift(root: Path, plan: dict, report: dict, plan_path: Path) -> list[str]:
    errors = []
    if report["operator_set"] != "swift-assertion-v1" or report["plan_sha256"] != digest(plan_path):
        errors.append("Swift report or inventory version differs")
    hashes = {}
    for paths in (plan["sources"], plan["tests"], plan["inputs"]):
        if not isinstance(paths, list) or len(paths) != len(set(paths)):
            raise ValueError("invalid Swift input paths")
        for name in paths:
            hashes[name] = digest(workspace_file(root, name))
    if not plan["sources"] or not plan["tests"] or not plan["inputs"]:
        errors.append("Swift inventory requires source, test, and configuration inputs")
    if any(not name.endswith(".swift") for name in plan["sources"]):
        errors.append("Swift inventory requires Swift sources")
    if plan["input_hashes"] != hashes:
        errors.append("Swift inventory discovery inputs changed")
    if report["input_hashes"] != hashes:
        errors.append("Swift source, test, or configuration changed")
    if not isinstance(plan["tool_version"], str) or not plan["tool_version"].strip():
        errors.append("Swift inventory must pin the mutation tool")
    if report["tool_version"] != plan["tool_version"]:
        errors.append("Swift mutation tool differs")
    if report["baseline"] != "passed":
        errors.append("Swift unmodified baseline did not pass")
    expected = [(row["source"], row["id"]) for row in plan["inventory"]]
    actual = [(row["source"], row["id"]) for row in report["results"]]
    if (not expected or len(set(expected)) != len(expected)
            or any(not isinstance(identifier, str) or not identifier.strip() for _, identifier in expected)
            or {source for source, _ in expected} != set(plan["sources"])
            or len(set(actual)) != len(actual) or set(actual) != set(expected)):
        errors.append("Swift mutant inventory is incomplete, duplicate, or unexpected")
    if any(row["state"] not in {"assertion_killed", "survived"} for row in report["results"]):
        errors.append("Swift run contains non-behavioral or incomplete results")
    return errors


def browser_assertions_completed(observation: dict) -> bool:
    return (
        type(observation.get("exit_code")) is int
        and observation["exit_code"] == 0
        and type(observation.get("checks")) is int
        and observation["checks"] > 0
        and isinstance(observation.get("failures"), list)
        and len(observation["failures"]) <= observation["checks"]
        and all(isinstance(name, str) and name.strip() for name in observation["failures"])
        and isinstance(observation.get("viewerErrors"), list)
        and all(isinstance(error, dict) and isinstance(error.get("name"), str)
                and isinstance(error.get("message"), str) and error["name"] != "SyntaxError"
                for error in observation["viewerErrors"])
    )


def check_browser_map(root: Path, plan: dict, report: dict, plan_path: Path) -> list[str]:
    errors = []
    profile = "browser-map-v1"
    if (plan["operator_set"] != profile or report["operator_set"] != profile
            or report["phase_scope_complete"] is not False):
        errors.append("unsupported browser mutation component format")
    if report["phase"] != plan["phase"]:
        errors.append("browser mutation phase differs")
    if not isinstance(plan["browser"], str) or not plan["browser"].strip() or report["browser"] != plan["browser"]:
        errors.append("browser version differs or is unpinned")
    paths = [
        plan_path.relative_to(root.resolve()).as_posix(),
        plan["source"], plan["test"], "scripts/tests/check_implementation_map_browser.py",
    ]
    files = {name: workspace_file(root, name) for name in paths}
    if len(set(files.values())) != len(paths) or report["input_hashes"] != {
        name: digest(path) for name, path in files.items()
    }:
        errors.append("browser mutation inputs changed or overlap")
    source = files[plan["source"]].read_text(encoding="utf-8")
    markers = source.split("<script>\n(() => {")
    inventory = plan["mutations"]
    if len(markers) != 2 or not inventory:
        errors.append("browser viewer or mutation inventory is missing")
    else:
        candidates = [(row["original"], row["replacement"]) for row in inventory]
        if len(set(candidates)) != len(candidates) or any(
            not before or before == after or markers[1].count(before) != 1 for before, after in candidates
        ):
            errors.append("browser mutation anchors are ambiguous or changed")
    expected = [row["id"] for row in inventory]
    actual = [row["id"] for row in report["results"]]
    if (not expected or any(not isinstance(point, str) or not point.strip() for point in expected)
            or len(set(expected)) != len(expected) or sorted(actual) != sorted(expected)):
        errors.append("browser mutation inventory is missing, duplicated or unexpected")
    baseline = report["baseline"]
    if (not browser_assertions_completed(baseline) or baseline["state"] != "passed"
            or baseline["failures"] or baseline["viewerErrors"]):
        errors.append("browser unmodified baseline did not pass")
    for row in report["results"]:
        observation = row["observed"]
        if not browser_assertions_completed(observation):
            errors.append("browser outcome lacks completed DOM assertions: " + row["id"])
        elif row["state"] == "killed" and observation["state"] == "failed" and observation["failures"]:
            continue
        elif row["state"] == "survived" and observation["state"] == "passed" and not (
            observation["failures"] or observation["viewerErrors"]
        ):
            continue
        else:
            errors.append("browser outcome lacks behavioral classification proof: " + row["id"])
    return errors


def check_mixed_mutations(root: Path, plan: dict, report: dict, plan_path: Path) -> list[str]:
    if plan.get("phase_scope_complete") is not True:
        return ["mutation plan does not cover complete phase scope"]
    if report["format"] != "mixed-v1" or report["plan_sha256"] != digest(plan_path):
        return ["mixed mutation report or plan changed"]
    if report["phase"] != plan["phase"]:
        return ["mutation phase differs"]
    components = plan["components"]
    reports = report["components"]
    if (not isinstance(components, dict) or not isinstance(reports, dict)
            or not components or components.keys() != reports.keys()):
        return ["mixed mutation component set differs or is empty"]
    scope = [workspace_file(root, path) for path in plan["sources"]]
    covered = []
    formats = set()
    outcomes = []
    errors = []
    for name, component in components.items():
        inventory = workspace_file(root, component["plan"])
        if component["plan_sha256"] != digest(inventory):
            errors.append(name + ": approved component inventory changed")
            continue
        definition = json.loads(inventory.read_text())
        result = reports[name]
        operator = component["operator_set"]
        formats.add(operator)
        if definition["phase"] != plan["phase"] or result["phase"] != plan["phase"]:
            errors.append(name + ": component phase differs")
        if operator == "python-ast-v1":
            sources = [group["source"] for group in definition["groups"]]
            issues = check_mutations(root, definition, result, inventory, component=True)
            outcomes.extend(result["results"])
        elif operator == "swift-assertion-v1":
            sources = definition["sources"]
            issues = check_swift(root, definition, result, inventory)
            outcomes.extend({"state": "killed" if row["state"] == "assertion_killed" else row["state"]}
                            for row in result["results"])
        elif operator == "browser-map-v1":
            sources = [definition["source"]]
            issues = check_browser_map(root, definition, result, inventory)
            outcomes.extend(result["results"])
        else:
            return [name + ": unsupported mutation component operator"]
        if not result["results"]:
            errors.append(name + ": component contains no mutants")
        covered.extend(workspace_file(root, path) for path in sources)
        errors.extend(name + ": " + issue for issue in issues)
    if len(set(scope)) != len(scope) or len(set(covered)) != len(covered) or set(scope) != set(covered):
        errors.append("mixed mutation source scope is incomplete, overlapping, or unexpected")
    if not {"python-ast-v1", "swift-assertion-v1"}.issubset(formats):
        errors.append("mixed mutation gate requires Python and Swift components")
    if not summary(outcomes)["passed"]:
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


def check_approved_evidence(root: Path, status: dict, phase: str, plan: dict,
                            plan_path: Path, report_path: Path) -> list[str]:
    gate = next((item for item in status["phase_gates"] if item["phase_id"] == phase), None)
    if gate is None or "mutation_evidence" not in gate:
        return []
    policy = gate["mutation_evidence"]
    if policy["format"] != "mixed-v1" or plan.get("format") != policy["format"]:
        return ["phase requires a mixed-v1 mutation plan"]
    required = policy.get("required_operator_sets")
    if required is not None and set(required) != {
        component["operator_set"] for component in plan["components"].values()
    }:
        return ["phase mutation operator sets differ from the required inventory"]
    required_sources = policy.get("required_sources")
    if (required is not None or "required_sources" in policy) and (
        not isinstance(required_sources, list)
        or not required_sources
        or len(set(required_sources)) != len(required_sources)
        or set(required_sources) != set(plan["sources"])
    ):
        return ["phase mutation source paths differ from the required inventory"]
    approvals = json.loads(workspace_file(root, policy["approval_file"]).read_text())
    if approvals["approved_plan_sha256"] is None or approvals["approved_report_sha256"] is None:
        return ["phase mutation plan or report is awaiting independent approval"]
    if approvals["approved_plan_sha256"] != digest(plan_path):
        return ["mutation plan does not match approved phase inventory"]
    if approvals["approved_report_sha256"] != digest(report_path):
        return ["mutation report does not match independently approved evidence"]
    return []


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
        check = check_mixed_mutations if plan.get("format") == "mixed-v1" else check_mutations
        errors = check(args.root, plan, report, args.plan)
        if plan["phase"] != args.phase:
            errors.append("requested phase differs from mutation plan")
        backlog = json.loads((args.root / "docs/backlog.json").read_text())
        status = json.loads((args.root / "docs/status.json").read_text())
        errors += check_approved_evidence(args.root, status, args.phase, plan, args.plan, args.mutations)
        errors += check_packages(args.root, backlog, status, args.phase)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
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
