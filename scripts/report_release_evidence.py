"""Read the release ledgers and reconcile structured paired component receipts."""

from __future__ import annotations

import json
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]
REVISION = re.compile(r"[0-9a-f]{40}")


def unique_members(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError("Duplicate JSON member.")
        result[name] = value
    return result


def read_json(path: Path) -> object:
    return json.loads(path.read_text(), object_pairs_hook=unique_members)


def read_receipt(root: Path, reference: str) -> dict | None:
    try:
        path = (root / reference).resolve()
    except (OSError, RuntimeError):
        raise ValueError("Receipt path cannot be resolved.") from None
    if not path.is_relative_to(root):
        raise ValueError("Receipt path leaves the repository.")
    try:
        receipt = read_json(path)
    except (OSError, UnicodeError, json.JSONDecodeError):
        raise ValueError("Structured receipt cannot be read.") from None
    return receipt if isinstance(receipt, dict) else None


def read_pair(root: Path, component: dict) -> tuple[dict, dict] | None:
    review_path = component.get("review_evidence")
    test_path = component.get("test_evidence")
    if not all(isinstance(path, str) and path.endswith(".json") for path in (review_path, test_path)):
        return None
    review = read_receipt(root, review_path)
    test = read_receipt(root, test_path)
    if not any(receipt and {"reviewer", "tester"}.intersection(receipt) for receipt in (review, test)):
        return None
    if (review is None or test is None or not {"reviewer", "revision", "verdict"} <= review.keys()
            or not {"tester", "revision", "verdict"} <= test.keys()):
        raise ValueError("Structured review and test receipts are incomplete.")
    return review, test


def verify_pair(review: dict, test: dict) -> None:
    revision = review["revision"]
    if not isinstance(revision, str) or not REVISION.fullmatch(revision) or test["revision"] != revision:
        raise ValueError("Review and test require the same full revision.")
    if review["verdict"] != "GREEN" or test["verdict"] != "GREEN":
        raise ValueError("A verified component requires green review and test verdicts.")
    reviewer = review["reviewer"]
    tester = test["tester"]
    if not all(isinstance(actor, str) and actor.strip() for actor in (reviewer, tester)):
        raise ValueError("Review and test require named actors.")
    if reviewer.strip() == tester.strip():
        raise ValueError("Code review and independent testing require distinct actors.")


def build_report(root: Path) -> dict:
    root = root.resolve()
    status = read_json(root / "docs/status.json")
    backlog = read_json(root / "docs/backlog.json")
    packages = backlog["work_packages"]
    mandatory = [item for item in backlog["requirements"] if item["priority"] == "must"]
    matched = 0
    manual = []
    inconsistencies = []
    for package in packages:
        for component in package.get("component_reviews", []):
            if component["state"] != "verified":
                continue
            try:
                pair = read_pair(root, component)
                if pair is None:
                    manual.append({"package": package["id"], "component": component["task_id"]})
                    continue
                verify_pair(*pair)
                matched += 1
            except ValueError as error:
                inconsistencies.append({"package": package["id"], "component": component["task_id"], "reason": str(error)})

    devices = next(package for package in packages if package["id"] == "P10-03")
    return {
        "phase_acceptance_pending": [gate["phase_id"] for gate in status["phase_gates"] if gate["state"] != "passed"],
        "mandatory_requirements": {
            "total": len(mandatory),
            "verified": sum(item["verification"]["state"] == "verified" for item in mandatory),
        },
        "physical_device_verification": {"package": devices["id"], "state": devices["state"]},
        "component_receipts": {"matched": matched, "manual_review": len(manual), "manual_components": manual,
                               "inconsistencies": inconsistencies},
    }


def main() -> int:
    try:
        report = build_report(ROOT)
    except (OSError, ValueError, KeyError, StopIteration, TypeError):
        print("Release evidence report could not read the project ledgers.", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return 1 if report["component_receipts"]["inconsistencies"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
