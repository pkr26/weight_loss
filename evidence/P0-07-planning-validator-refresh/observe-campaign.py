"""Retain complete test output from the unchanged frozen Python mutation runner."""

import argparse
import importlib.util
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
from threading import local
from types import SimpleNamespace


PLAN = "config/mutation-plan.P0-planning-validator-current.json"
RUNNER = "scripts/mutation_test.py"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def direct_file(path):
    require(path.is_file() and path.resolve(strict=True) == path, f"Expected a direct input file at {path}")
    return path


def digest(path):
    value = sha256()
    with direct_file(path).open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def candidate_key(candidate):
    return f"point-{candidate['index']}-{candidate.get('slot', 'single')}"


def check_inputs(root, frozen):
    files = frozen["hashed_files"]
    require(RUNNER in files and PLAN in files and frozen["phase_scope_complete"] is False,
            "Frozen planner inputs are incomplete")
    for name, expected in files.items():
        relative = Path(name)
        require(not relative.is_absolute() and ".." not in relative.parts and digest(root / relative) == expected,
                f"Frozen planner input differs at {name}")


def load_runner(root):
    path = root / RUNNER
    spec = importlib.util.spec_from_file_location("frozen_planning_mutation_runner", path)
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)
    return runner


def attach(runner, output):
    worker = local()
    evaluate = runner.evaluate

    def evaluate_one(root, group, candidate, timeout, **options):
        worker.key = candidate_key(candidate)
        try:
            return evaluate(root, group, candidate, timeout, **options)
        finally:
            del worker.key

    def observe(command, **kwargs):
        key = getattr(worker, "key", "baseline")
        log = output / f"{key}.txt"
        stream = kwargs["stdout"]
        status = {"command": command, "workspace": str(kwargs["cwd"]), "exit_code": None, "exception": None}
        try:
            process = subprocess.run(command, **kwargs)
            status["exit_code"] = process.returncode
            return process
        except (OSError, subprocess.TimeoutExpired) as error:
            status["exception"] = type(error).__name__
            raise
        finally:
            offset = stream.tell()
            try:
                stream.seek(0)
                with log.open("xb") as destination:
                    shutil.copyfileobj(stream, destination, 1024 * 1024)
            finally:
                stream.seek(offset)
            status["bytes"] = log.stat().st_size
            status["sha256"] = digest(log)
            with (output / f"{key}.json").open("x") as receipt:
                receipt.write(json.dumps(status, sort_keys=True, allow_nan=False) + "\n")

    runner.evaluate = evaluate_one
    runner.subprocess = SimpleNamespace(run=observe, STDOUT=subprocess.STDOUT, TimeoutExpired=subprocess.TimeoutExpired)


def observe_campaign(root, freeze_path, output, jobs, timeout):
    require(root.is_dir() and root == root.resolve(strict=True) and output.parent == output.parent.resolve(strict=True)
            and not output.is_relative_to(root), "Use direct frozen and separate output directories")
    frozen = json.loads(direct_file(freeze_path).read_bytes())
    check_inputs(root, frozen)
    runner = load_runner(root)
    plan = json.loads((root / PLAN).read_bytes())
    source, = plan["groups"]
    require(plan["phase"] == "P0" and plan["phase_scope_complete"] is False
            and len(runner.candidates((root / source["source"]).read_text())) == frozen["declared_candidates"] == 170,
            "Frozen planning mutation scope differs")
    output.mkdir()
    logs = output / "observations"
    logs.mkdir()
    attach(runner, logs)
    code = runner.main(["--root", str(root), "--plan", str(root / PLAN), "--jobs", str(jobs),
                        "--timeout", str(timeout), "--output", str(output / "mutations.json")])
    check_inputs(root, frozen)
    return code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--freeze", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--timeout", type=int, default=120)
    args = parser.parse_args()
    try:
        return observe_campaign(args.root.absolute(), args.freeze.absolute(), args.output.absolute(), args.jobs, args.timeout)
    except (AttributeError, OSError, KeyError, TypeError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
