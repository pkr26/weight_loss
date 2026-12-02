"""Retain complete test output from the unchanged frozen Python mutation runner."""

import argparse
from base64 import b64decode, b64encode
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import gettempdir
from threading import local
from types import ModuleType, SimpleNamespace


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


def git_inventory(repository, revision, frozen):
    require(repository.is_dir() and repository.resolve(strict=True) == repository
            and re.fullmatch(r"[0-9a-f]{40}", revision) and frozen["revision"] == revision,
            "Use the direct repository and exact frozen Git revision")
    git = ["git", "--no-replace-objects", "-C", str(repository)]
    require(subprocess.check_output(git + ["cat-file", "-t", revision], timeout=15) == b"commit\n"
            and subprocess.check_output(git + ["rev-parse", revision + "^{tree}"], timeout=15).decode().strip() == frozen["tree"],
            "The frozen Git commit or tree differs")
    entries = subprocess.check_output(git + ["ls-tree", "-r", "-z", revision], timeout=15)
    require(sha256(entries).hexdigest() == frozen["tracked_inventory_sha256"], "The frozen Git path inventory differs")
    inventory = {}
    for line in entries.split(b"\0"):
        if line:
            metadata, name = line.split(b"\t", 1)
            mode, kind, blob = metadata.decode("ascii").split()
            name = name.decode("utf-8")
            require(mode in {"100644", "100755"} and kind == "blob" and name not in inventory,
                    "Unexpected tracked file type or repeated path")
            inventory[name] = blob
    require(len(inventory) == frozen["tracked_file_count"], "The tracked file count differs")
    return inventory


def check_inputs(root, frozen, inventory):
    files = frozen["hashed_files"]
    require(RUNNER in files and PLAN in files and len(files) == frozen["hashed_file_count"]
            and frozen["phase_scope_complete"] is False and files.keys() <= inventory.keys(),
            "Frozen planner inputs are incomplete")
    observed, directories = set(), set()
    expected_directories = {parent.as_posix() for name in inventory for parent in Path(name).parents if parent != Path(".")}
    for path in root.rglob("*"):
        require(not path.is_symlink(), f"Unexpected alias in the frozen planner tree at {path}")
        name = path.relative_to(root).as_posix()
        if path.is_dir():
            directories.add(name)
        else:
            require(path.is_file(), f"Expected a regular frozen planner file at {path}")
            observed.add(name)
    require(observed == inventory.keys() and directories == expected_directories,
            "The frozen planner link-existence inventory differs")
    for name, expected in files.items():
        raw = direct_file(root / name).read_bytes()
        blob = sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()
        require(sha256(raw).hexdigest() == expected and blob == inventory[name],
                f"Frozen planner input differs at {name}")


def load_runner(root, expected):
    path = root / RUNNER
    raw = direct_file(path).read_bytes()
    require(sha256(raw).hexdigest() == expected, "The frozen runner source changed before it could be loaded")
    runner = ModuleType("frozen_planning_mutation_runner")
    runner.__file__ = str(path)
    exec(compile(raw, str(path), "exec", dont_inherit=True), runner.__dict__)
    return runner


def attach(runner, output, observer=None):
    worker = local()
    evaluate = runner.evaluate

    def evaluate_one(root, group, candidate, timeout, **options):
        worker.candidate = candidate
        try:
            return evaluate(root, group, candidate, timeout, **options)
        finally:
            del worker.candidate

    def observe(command, **kwargs):
        candidate = getattr(worker, "candidate", None)
        key = "baseline" if candidate is None else candidate_key(candidate)
        log = output / f"{key}.txt"
        stream = kwargs["stdout"]
        status = {"command": command, "workspace": str(kwargs["cwd"]), "exit_code": None, "exception": None,
                  "unittest_receipt": None, "candidate": candidate}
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
            if observer is not None and len(command) >= 3 and command[1] == str(observer):
                receipt = Path(command[2])
                if receipt.exists():
                    location = receipt.resolve(strict=True)
                    require(not receipt.is_symlink() and not receipt.parent.is_symlink()
                            and location.parent.parent == Path(gettempdir()).resolve(strict=True),
                            "The runner's temporary unittest receipt differs")
                    raw = direct_file(location).read_bytes()
                    status["unittest_receipt"] = b64encode(raw).decode("ascii")
            with (output / f"{key}.json").open("x") as receipt:
                receipt.write(json.dumps(status, sort_keys=True, allow_nan=False) + "\n")

    runner.evaluate = evaluate_one
    runner.subprocess = SimpleNamespace(run=observe, STDOUT=subprocess.STDOUT, TimeoutExpired=subprocess.TimeoutExpired)


def verify_observations(logs, report, command, observer, runner):
    rows = {candidate_key(row): row for row in report["results"] if row["state"] != "invalid"}
    require(len(rows) == sum(row["state"] != "invalid" for row in report["results"])
            and len(report["baselines"]) == 1, "Repeated candidate identity or missing baseline in raw report")
    rows["baseline"] = report["baselines"][0]
    baseline_receipt = rows["baseline"].get("unittest")
    require({path.name for path in logs.iterdir()} == {key + suffix for key in rows for suffix in (".txt", ".json")},
            "The complete test transcript inventory differs")
    workspaces = set()
    complete_states = {"passed": 0, "survived": 0, "failed": 1, "killed": 1}
    for key, row in rows.items():
        data = direct_file(logs / f"{key}.txt").read_bytes()
        record = json.loads(direct_file(logs / f"{key}.json").read_bytes())
        args = record["command"]
        receipt_path = Path(args[2])
        workspace = Path(record["workspace"])
        prefix = "fasting-mutation-baseline-" if key == "baseline" else "fasting-mutant-"
        expected_tail = data[-2500:].decode("utf-8", errors="replace")
        code, exception, state = record["exit_code"], record["exception"], row["state"]
        actual_receipt = record["unittest_receipt"]
        receipt, invalid_receipt = None, False
        if actual_receipt is not None:
            raw = b64decode(actual_receipt, validate=True)
            require(b64encode(raw).decode("ascii") == actual_receipt, "The recorded raw unittest bytes differ")
            try:
                receipt = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                invalid_receipt = True
        identity = record["candidate"]
        if key == "baseline":
            candidate_matches = identity is None
        else:
            fields = {"index", "operator", "replacement", "line"}
            if "slot" in row:
                fields.add("slot")
            candidate_matches = identity == {field: row[field] for field in fields}
        allowed_states = {"passed", "failed"} if key == "baseline" else {"killed", "survived"}
        if state in complete_states:
            valid_exit = (state in allowed_states and type(code) is int and code == complete_states[state]
                          and exception is None and runner.completed_unittest(receipt, code)
                          and (key == "baseline" or runner.same_unittest_counts(baseline_receipt, receipt)))
        elif state == "timeout":
            valid_exit = code is None and exception == "TimeoutExpired"
        elif invalid_receipt:
            valid_exit = state == "infrastructure_error" and type(code) is int and exception is None
        else:
            valid_exit = state == "infrastructure_error" and (
                (code is None and isinstance(exception, str) and exception != "TimeoutExpired")
                or (type(code) is int and exception is None)
            )
        discarded = state == "timeout" or (state == "infrastructure_error" and invalid_receipt)
        if discarded:
            # The original runner omits partial results on timeout or an unreadable receipt.
            result_matches = not {"exit_code", "output_tail", "unittest"} & row.keys()
        else:
            tail_matches = row.get("output_tail") == expected_tail if code is not None else "output_tail" not in row
            result_matches = code == row.get("exit_code") and receipt == row.get("unittest") and tail_matches
        require(type(record["bytes"]) is int and record["bytes"] == len(data) and record["sha256"] == sha256(data).hexdigest()
                and args[:2] == [command[0], str(observer)] and len(args) == len(command)
                and receipt_path.is_absolute() and receipt_path.name == "unittest.json"
                and receipt_path.parent.name.startswith("fasting-test-receipt-") and args[3:] == command[3:]
                and workspace.is_absolute() and ".." not in workspace.parts and workspace.name == "project"
                and workspace.parent.name.startswith(prefix) and workspace not in workspaces
                and result_matches and candidate_matches and valid_exit and (not invalid_receipt or discarded),
                f"The raw test transcript differs for {key}")
        workspaces.add(workspace)


def verify_report_inventory(report, candidates, source, plan_hash):
    require(report["plan_sha256"] == plan_hash and len(report["baselines"]) == 1
            and report["baselines"][0]["source"] == source, "The raw report plan or baseline differs")
    if report["baselines"][0]["state"] != "passed":
        require(report["results"] == [], "Candidate tests appeared without a passed baseline")
        return
    expected = {candidate_key(item): item for item in candidates}
    rows = report["results"]
    require(len(rows) == len(expected) == len(candidates)
            and {candidate_key(row) for row in rows} == expected.keys(), "The raw candidate inventory differs")
    for row in rows:
        require(row["source"] == source and all(row[key] == value for key, value in expected[candidate_key(row)].items()),
                "The raw candidate identity differs from the frozen plan")


def observe_campaign(root, repository, revision, freeze_path, output, jobs, timeout):
    require(root.is_dir() and root == root.resolve(strict=True) and output.parent == output.parent.resolve(strict=True)
            and not output.is_relative_to(root), "Use direct frozen and separate output directories")
    frozen = json.loads(direct_file(freeze_path).read_bytes())
    inventory = git_inventory(repository, revision, frozen)
    check_inputs(root, frozen, inventory)
    runner = load_runner(root, frozen["hashed_files"][RUNNER])
    plan = json.loads((root / PLAN).read_bytes())
    source, = plan["groups"]
    inputs = set(runner.input_paths(root, source)) | set(source["tests"]) | {source["source"], PLAN}
    candidates = runner.candidates((root / source["source"]).read_text())
    require(plan["phase"] == "P0" and plan["phase_scope_complete"] is False
            and frozen["hashed_files"].keys() == inputs and runner.uses_unittest(source["command"])
            and len(candidates) == frozen["declared_candidates"] == 170,
            "Frozen planning mutation scope differs")
    output.mkdir()
    logs = output / "observations"
    logs.mkdir()
    observer = root / runner.UNITTEST_OBSERVER
    attach(runner, logs, observer)
    code = runner.main(["--root", str(root), "--plan", str(root / PLAN), "--jobs", str(jobs),
                        "--timeout", str(timeout), "--output", str(output / "mutations.json")])
    check_inputs(root, frozen, inventory)
    report = json.loads(direct_file(output / "mutations.json").read_bytes())
    verify_report_inventory(report, candidates, source["source"], frozen["hashed_files"][PLAN])
    verify_observations(logs, report, source["command"], observer, runner)
    summary = runner.summary(report["results"])
    baseline_passed = report["baselines"][0]["state"] == "passed"
    summary["passed"] = summary["passed"] and baseline_passed
    require(report["baselines_passed"] is baseline_passed and report["summary"] == summary
            and code == (0 if summary["passed"] else 1), "The raw report summary or runner exit differs")
    return code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--repository", required=True, type=Path)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--freeze", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--timeout", type=int, default=120)
    args = parser.parse_args()
    try:
        return observe_campaign(args.root.absolute(), args.repository.absolute(), args.revision, args.freeze.absolute(),
                                args.output.absolute(), args.jobs, args.timeout)
    except (AttributeError, OSError, KeyError, IndexError, TypeError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
