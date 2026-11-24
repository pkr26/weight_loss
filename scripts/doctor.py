#!/usr/bin/env python3
"""Read-only P0 toolchain checks. A partial environment is a failure, not a lock."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def probe(command: list[str]) -> dict:
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=20,
                                check=False)
        return {"exit_code": result.returncode, "output": result.stdout.strip()[:2048]}
    except FileNotFoundError:
        return {"exit_code": None, "output": "tool_not_found"}
    except subprocess.TimeoutExpired:
        return {"exit_code": None, "output": "probe_timed_out"}
    except OSError:
        return {"exit_code": None, "output": "probe_unavailable"}


def inspect_tool(spec: dict, observation: dict) -> dict:
    expected = spec["expected"]
    if observation["exit_code"] != 0:
        state = "unavailable"
    elif not expected:
        state = "unpinned"
    elif expected != observation["output"]:
        state = "version_mismatch"
    else:
        state = "passed"
    return {"id": spec["id"], "command": spec["command"], "expected": expected,
            "state": state, **observation}


def check(config: dict, observations: list[dict]) -> dict:
    specs = config["tools"]
    if len(observations) != len(specs):
        raise ValueError("one observation per tool is required")
    results = [inspect_tool(spec, observed) for spec, observed in zip(specs, observations)]
    passed = bool(results) and all(item["state"] == "passed" for item in results)
    passed = passed and not config["unresolved_locks"]
    return {"schema_version": 1, "scope": "toolchain_only", "passed": passed,
            "tools": results, "unresolved_locks": config["unresolved_locks"]}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "config/toolchain.json")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        config = json.loads(args.config.read_text())
        report = check(config, [probe(spec["command"]) for spec in config["tools"]])
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print("doctor: invalid tool configuration: " + type(exc).__name__, file=sys.stderr)
        return 2
    encoded = json.dumps(report, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(encoded)
    print(encoded, end="")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
