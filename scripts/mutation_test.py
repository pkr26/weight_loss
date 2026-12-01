#!/usr/bin/env python3
"""Isolated, first-order Python AST mutations; no timeout or invalid mutant is a kill."""
from __future__ import annotations

import argparse
import ast
from concurrent.futures import ThreadPoolExecutor
import copy
from glob import has_magic
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
UNITTEST_OBSERVER = Path("scripts/mutation_unittest.py")
OPERATORS = {
    ast.Eq: ast.NotEq, ast.NotEq: ast.Eq,
    ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt,
    ast.In: ast.NotIn, ast.NotIn: ast.In, ast.Is: ast.IsNot, ast.IsNot: ast.Is,
    ast.And: ast.Or, ast.Or: ast.And,
    ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Div, ast.Div: ast.Mult,
}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def input_paths(root: Path, group: dict) -> list[str]:
    paths = group.get("inputs", [])
    patterns = group.get("input_globs", [])
    if not isinstance(paths, list) or not isinstance(patterns, list):
        raise ValueError("mutation inputs and input globs must be lists")
    if any(not isinstance(item, str) or not item for item in paths + patterns):
        raise ValueError("mutation inputs and input globs must be nonempty strings")
    expanded = set(paths)
    for pattern in patterns:
        path = Path(pattern)
        if path.is_absolute() or ".." in path.parts:
            raise ValueError("mutation input globs must stay in the workspace")
        prefix = root
        for part in path.parts:
            if has_magic(part):
                break
            prefix /= part
            if prefix.is_symlink() and prefix.is_dir():
                raise ValueError("mutation input glob includes a symlinked directory")
        # Path.glob does not recurse into directory symlinks, but copytree follows them.
        if prefix.is_dir() and any(child.is_symlink() and child.is_dir() for child in prefix.rglob("*")):
            raise ValueError("mutation input glob includes a symlinked directory")
        matches = {match.relative_to(root).as_posix() for match in root.glob(pattern) if match.is_file()}
        if not matches:
            raise ValueError("mutation input glob matches no files: " + pattern)
        expanded.update(matches)
    return sorted(expanded)


def validate_plan(root: Path, plan: dict) -> None:
    """Validate all mutation inputs before running any command or changing a clone."""
    if not isinstance(plan["groups"], list):
        raise ValueError("mutation groups must be a list")
    sources = set()
    for group in plan["groups"]:
        source = group["source"]
        identity = (root / source).resolve()
        if identity in sources:
            raise ValueError("duplicate mutation source")
        sources.add(identity)
        if not isinstance(group["tests"], list) or not isinstance(group["command"], list):
            raise ValueError("test files and command must be lists")
        if not group["tests"] or not group["command"]:
            raise ValueError("test files and command are required")
        for relative in [source] + group["tests"] + input_paths(root, group):
            path = Path(relative)
            if path.is_absolute() or ".." in path.parts:
                raise ValueError("mutation paths must stay in the workspace")
            resolved = (root / path).resolve()
            if not resolved.is_relative_to(root.resolve()) or not resolved.is_file():
                raise ValueError("mutation input must be a contained regular file")
        if not source.endswith(".py"):
            raise ValueError("python-ast-v1 requires a Python source")
        if any(not isinstance(part, str) or not part for part in group["command"]):
            raise ValueError("command arguments must be nonempty strings")


def candidates(source: str) -> list[dict]:
    tree = ast.parse(source)
    found = []
    for index, node in enumerate(ast.walk(tree)):
        if isinstance(node, ast.Compare):
            for slot, op in enumerate(node.ops):
                found.append({"index": index, "slot": slot, "operator": type(op).__name__,
                              "replacement": OPERATORS[type(op)].__name__})
        elif isinstance(node, (ast.BoolOp, ast.BinOp)) and type(node.op) in OPERATORS:
            found.append({"index": index, "operator": type(node.op).__name__,
                          "replacement": OPERATORS[type(node.op)].__name__})
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            found.append({"index": index, "operator": "Not", "replacement": "operand"})
        elif isinstance(node, ast.Constant) and type(node.value) is bool:
            found.append({"index": index, "operator": "bool", "replacement": str(not node.value)})
    nodes = list(ast.walk(tree))
    for candidate in found:
        candidate["line"] = nodes[candidate["index"]].lineno
    return found


def mutate(source: str, candidate: dict) -> str:
    tree = ast.parse(source)
    selected = list(ast.walk(tree))[candidate["index"]]
    if isinstance(selected, ast.Compare):
        replacement = copy.deepcopy(selected)
        replacement.ops[candidate["slot"]] = OPERATORS[type(selected.ops[candidate["slot"]])]()
    elif isinstance(selected, (ast.BoolOp, ast.BinOp)):
        replacement = copy.deepcopy(selected)
        replacement.op = OPERATORS[type(selected.op)]()
    elif isinstance(selected, ast.UnaryOp):
        replacement = selected.operand
    else:
        replacement = ast.Constant(value=not selected.value)

    class Replace(ast.NodeTransformer):
        def generic_visit(self, node):
            if node is selected:
                return copy.deepcopy(replacement)
            return super().generic_visit(node)

    changed = ast.fix_missing_locations(Replace().visit(tree))
    return ast.unparse(changed) + "\n"


def uses_unittest(command: list[str]) -> bool:
    return command[1:3] == ["-m", "unittest"]


def completed_unittest(receipt: dict | None, exit_code: int) -> bool:
    return (
        isinstance(receipt, dict)
        and receipt.get("fixture_failure") is False
        and type(receipt.get("ran")) is int
        and type(receipt.get("skipped")) is int
        and 0 <= receipt["skipped"] < receipt["ran"]
        and (exit_code, receipt.get("summary")) in ((0, "OK"), (1, "FAILED"))
    )


def same_unittest_counts(baseline: dict, receipt: dict) -> bool:
    return baseline["ran"] == receipt["ran"] and baseline["skipped"] == receipt["skipped"]


def run_command(command: list[str], root: Path, timeout: int, *, observer: Path | None = None) -> dict:
    observe_unittest = uses_unittest(command)
    receipt = None
    try:
        with tempfile.TemporaryDirectory(prefix="fasting-test-receipt-") as directory, \
                tempfile.TemporaryFile() as output:
            run = command
            if observe_unittest:
                receipt_path = Path(directory) / "unittest.json"
                runner_path = observer or ROOT / UNITTEST_OBSERVER
                run = [command[0], str(runner_path), str(receipt_path), *command[3:]]
            result = subprocess.run(run, cwd=root, stdout=output, stderr=subprocess.STDOUT,
                                    timeout=timeout, check=False)
            if observe_unittest and receipt_path.is_file():
                receipt = json.loads(receipt_path.read_text())
            output.seek(0, 2)
            size = output.tell()
            output.seek(max(0, size - 2500))
            output_tail = output.read().decode("utf-8", errors="replace")
    except subprocess.TimeoutExpired:
        return {"state": "timeout"}
    except (OSError, ValueError):
        return {"state": "infrastructure_error"}
    state = "passed" if result.returncode == 0 else "failed"
    if result.returncode < 0:
        state = "infrastructure_error"
    observation = {"state": state, "exit_code": result.returncode, "output_tail": output_tail}
    if observe_unittest:
        observation["unittest"] = receipt
        if not completed_unittest(receipt, result.returncode):
            observation["state"] = "infrastructure_error"
    return observation


def clone(root: Path, target: Path) -> None:
    shutil.copytree(root, target, ignore=shutil.ignore_patterns(
        ".git", "__pycache__", ".DS_Store", ".build", ".venv", "node_modules"))


def evaluate(root: Path, group: dict, candidate: dict, timeout: int, *,
             observer: Path | None = None, baseline_unittest: dict | None = None) -> dict:
    relative = group["source"]
    with tempfile.TemporaryDirectory(prefix="fasting-mutant-") as directory:
        sandbox = Path(directory) / "project"
        clone(root, sandbox)
        path = sandbox / relative
        changed = mutate(path.read_text(), candidate)
        try:
            compile(changed, relative, "exec")
        except SyntaxError:
            return {**candidate, "source": relative, "state": "invalid"}
        path.write_text(changed)
        result = run_command(group["command"], sandbox, timeout, observer=observer)
    if baseline_unittest and result["state"] in {"passed", "failed"}:
        if not same_unittest_counts(baseline_unittest, result["unittest"]):
            result["state"] = "infrastructure_error"
    state = {"passed": "survived", "failed": "killed"}.get(result["state"], result["state"])
    return {**candidate, "source": relative, **result, "state": state}


def summary(results: list[dict]) -> dict:
    counts = {state: sum(item["state"] == state for item in results)
              for state in ("killed", "survived", "invalid", "timeout", "infrastructure_error")}
    denominator = counts["killed"] + counts["survived"]
    complete = bool(denominator) and denominator == len(results)
    return {**counts, "total": len(results), "complete": complete,
            "kill_rate": counts["killed"] / denominator if denominator else None,
            "passed": complete and 100 * counts["killed"] > 95 * denominator}


def execute(root: Path, plan: dict, timeout: int, jobs: int) -> dict:
    validate_plan(root, plan)
    groups = plan["groups"]
    selected_observer = (root / UNITTEST_OBSERVER).resolve()
    observer = selected_observer if selected_observer.is_file() else None
    baselines, results, sources, tests, inputs = [], [], {}, {}, {}
    for group in groups:
        relative = group["source"]
        sources[relative] = digest(root / relative)
        for test in group["tests"]:
            tests[test] = digest(root / test)
        for relative_input in input_paths(root, group):
            inputs[relative_input] = digest(root / relative_input)
        with tempfile.TemporaryDirectory(prefix="fasting-mutation-baseline-") as directory:
            sandbox = Path(directory) / "project"
            clone(root, sandbox)
            baseline = run_command(group["command"], sandbox, timeout, observer=observer)
        baselines.append({"source": relative, "command": group["command"], **baseline})
        if baseline["state"] != "passed":
            break
        all_candidates = candidates((root / relative).read_text())
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            results.extend(pool.map(
                lambda item: evaluate(root, group, item, timeout, observer=observer,
                                      baseline_unittest=baseline.get("unittest")),
                all_candidates,
            ))
    complete_baseline = bool(groups) and len(baselines) == len(groups)
    complete_baseline = complete_baseline and all(item["state"] == "passed" for item in baselines)
    metrics = summary(results)
    metrics["passed"] = metrics["passed"] and complete_baseline
    return {"schema_version": 1, "phase": plan["phase"], "operator_set": "python-ast-v1",
            "operators": "comparison boundaries/inversion, membership/identity inversion, and/or, arithmetic replacement, remove not, invert boolean literals",
            "exclusions": "No string/numeric literal, statement deletion or language other than Python in v1; no survivor exclusions.",
            "source_hashes": sources, "test_hashes": tests, "input_hashes": inputs,
            "baselines": baselines, "baselines_passed": complete_baseline,
            "results": results, "summary": metrics}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--timeout", type=int, default=45)
    args = parser.parse_args(argv)
    if args.jobs < 1 or args.timeout < 1:
        parser.error("jobs and timeout must be positive")
    plan = json.loads(args.plan.read_text())
    report = execute(args.root, plan, args.timeout, args.jobs)
    report["plan_sha256"] = digest(args.plan)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report["summary"], sort_keys=True))
    return 0 if report["summary"]["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
