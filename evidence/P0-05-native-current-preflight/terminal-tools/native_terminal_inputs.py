"""Derive sealed native evidence paths from one finished launcher directory."""
from dataclasses import dataclass
from datetime import datetime
import hashlib
import json
from pathlib import Path
import subprocess
from uuid import UUID


def exact_path(path, *, directory=False):
    try:
        resolved = path.resolve(strict=True)
    except RuntimeError as error:
        raise ValueError(f"Invalid retained path: {path}") from error
    if resolved != path or (not resolved.is_dir() if directory else not resolved.is_file()):
        kind = "directory" if directory else "file"
        raise ValueError(f"Expected a direct retained {kind}: {path}")
    return resolved


def read_json(path):
    record = json.loads(exact_path(path).read_text())
    if not isinstance(record, dict):
        raise ValueError(f"Expected an object in {path}")
    return record


def digest(path):
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def moment(value):
    if not isinstance(value, str):
        raise ValueError("Expected an ISO time with timezone")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("Terminal time must include a timezone")
    return parsed.replace(microsecond=0)


@dataclass(frozen=True)
class TerminalRun:
    root: Path
    exit_code: int
    cleanup_exit: int
    report: dict
    archive: Path
    manifest: dict
    artifacts: Path


def check_writers(root, wrapper_pid):
    try:
        commands = subprocess.check_output(["ps", "-Ao", "pid=,command="], text=True, timeout=10)
    except subprocess.SubprocessError as error:
        raise ValueError("Could not confirm evidence writers have exited") from error
    for item in commands.splitlines():
        fields = item.split(maxsplit=2)
        if len(fields) < 2:
            continue
        pid, executable = fields[:2]
        command = fields[2] if len(fields) == 3 else ""
        if pid == str(wrapper_pid) and str(root / "launch.sh") in f"{executable} {command}":
            raise ValueError("Campaign launcher is still active")
        tool = Path(executable).name
        if tool in ("mutantkit", "xcodebuild", "xcresulttool", "xcrun") and str(root / "Navigation") in command:
            raise ValueError(f"Campaign evidence writer is still active: {tool}")


def open_terminal_run(directory):
    if directory.is_symlink():
        raise ValueError("The campaign directory cannot be a symlink")
    try:
        root = directory.resolve(strict=True)
    except RuntimeError as error:
        raise ValueError("Invalid campaign directory") from error
    if not root.is_dir():
        raise ValueError("Expected a campaign directory")
    exit_code = int(exact_path(root / "exit.txt").read_text().strip())
    finished = moment(exact_path(root / "exited-at.txt").read_text().strip())
    cleanup_exit = int(exact_path(root / "cleanup-exit.txt").read_text().strip())
    started = moment(exact_path(root / "started-at.txt").read_text().strip())
    wrapper_pid = int(exact_path(root / "wrapper-pid.txt").read_text().strip())
    if started > finished or wrapper_pid <= 0 or exit_code < 0 or cleanup_exit < 0:
        raise ValueError("Invalid launcher terminal receipts")
    check_writers(root, wrapper_pid)

    report = read_json(root / "results.json")
    if not started <= moment(report["startedAt"]) <= moment(report["finishedAt"]) <= finished:
        raise ValueError("Campaign report timestamps differ from the launcher receipts")
    reference = report["evidenceArchive"]
    run_id = reference["runID"]
    if not isinstance(run_id, str) or str(UUID(run_id)).lower() != run_id.lower():
        raise ValueError("Invalid evidence archive ID")
    retained = root / "Navigation" / ".mutantkit"
    archive = exact_path(retained / "evidence" / run_id, directory=True)
    manifest = read_json(archive / "manifest.json")
    if (manifest["runID"] != run_id or manifest["planID"] != report["planID"]
            or reference["manifestHash"] != digest(archive / "manifest.json")):
        raise ValueError("Campaign report differs from the sealed evidence archive")
    return TerminalRun(root, exit_code, cleanup_exit, report, archive, manifest, retained / "artifacts")


def read_observation(terminal, entry):
    name = entry["file"]
    if not isinstance(name, str):
        raise ValueError("Raw observation filename must be a string")
    file = Path(name)
    if len(file.parts) != 1 or str(file) in ("", ".", "..", "/"):
        raise ValueError("Raw observation filename must be one path component")
    observation = terminal.archive / "observations" / file
    raw = read_json(observation)
    if (digest(observation) != entry["hash"] or raw["mutationID"] != entry["mutationID"]
            or raw["planID"] != terminal.manifest["planID"]
            or raw["runID"] != terminal.manifest["runID"]):
        raise ValueError("Raw observation differs from its sealed run and mutation")
    return raw
