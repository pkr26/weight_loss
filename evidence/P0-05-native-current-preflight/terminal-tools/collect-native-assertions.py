"""Export sealed XCResult evidence for independent review, without admitting kills."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from native_terminal_inputs import exact_path, open_terminal_run, read_json, read_observation


def export(path, destination, command, *flags):
    result = subprocess.check_output(
        ["xcrun", "xcresulttool", "get", "test-results", command, "--path", str(path), *flags],
        stderr=subprocess.PIPE,
        timeout=30,
    )
    destination.write_bytes(result)
    return json.loads(result)


def bundle_path(root, identifier, reference):
    if not isinstance(reference, str):
        raise ValueError("retained XCResult reference must be a string")
    relative = Path(reference)
    if (relative.is_absolute() or ".." in relative.parts or len(relative.parts) < 2
            or relative.parts[0] != identifier or relative.suffix != ".xcresult"):
        raise ValueError("result bundle reference does not belong to this mutation")
    bundle = exact_path(root / relative, directory=True)
    if any(child.is_symlink() for child in bundle.rglob("*")):
        raise ValueError("Retained XCResult contains a symlink")
    return bundle


def check_sealed_assertion(row, raw):
    evidence = row["evidence"]
    observed = raw["observations"]
    applied = observed["sourceApplication"]["applied"]["_0"]
    for field in ("resultArtifact", "sourceBeforeHash", "sourceAfterHash", "buildProductHash"):
        if not isinstance(applied[field], str) or not applied[field] or evidence[field] != applied[field]:
            raise ValueError(f"Report {field} differs from the sealed observation")
    tests = observed["test"]["run"]
    if (tests["status"] != "failed"
            or tests["summary"]["failingTests"] != row["testSummary"]["failingTests"]):
        raise ValueError("Report's failed tests differ from the sealed observation")


def collect(row, artifact_root, destination):
    evidence = row["evidence"]
    artifact = bundle_path(artifact_root, row["point"]["id"], evidence["resultArtifact"])
    destination.mkdir()
    summary_path = destination / "summary.json"
    summary = export(artifact, summary_path, "summary")
    export(artifact, destination / "tests.json", "tests")
    matches = {}
    for failure in summary.get("testFailures", []):
        identifier = failure["testIdentifierURL"]
        matches.setdefault(identifier, []).append(failure["failureText"])
    for index, identifier in enumerate(matches, start=1):
        export(artifact, destination / f"test-details-{index}.json", "test-details",
               "--test-id", identifier)
    questions = []
    if summary.get("result") != "Failed" or summary.get("failedTests", 0) < 1 or not matches:
        questions.append("No completed named failed XCTest result")
    if summary.get("runtimeWarnings") or summary.get("skippedTests", 0) != 0:
        questions.append("Review runtime warnings or skipped tests")
    return {
        "archive_path": evidence["resultArtifact"],
        "summary_sha256": hashlib.sha256(summary_path.read_bytes()).hexdigest(),
        "engine_failing_tests": row["testSummary"]["failingTests"],
        "xcresult_failures": matches,
        "assertion_attribution": evidence.get("assertionKillAttribution"),
        "source_before_hash": evidence.get("sourceBeforeHash"),
        "source_after_hash": evidence.get("sourceAfterHash"),
        "build_product_hash": evidence.get("buildProductHash"),
        "review_questions": questions,
        "admitted": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--id", action="append", dest="ids")
    args = parser.parse_args()
    try:
        terminal = open_terminal_run(args.run)
        report = terminal.report
        plan = read_json(terminal.root / "plan.json")
        planned = {point["id"]: point for point in plan["mutations"]}
        manifest_entries = terminal.manifest["entries"]
        receipts = {entry["mutationID"]: entry for entry in manifest_entries}
    except (OSError, KeyError, ValueError, TypeError, subprocess.SubprocessError) as error:
        parser.exit(2, f"Cannot open sealed campaign: {error}\n")
    if args.output.exists() or args.output.resolve().is_relative_to(terminal.root / "Navigation"):
        parser.error("Use a new output directory outside the retained native source and artifacts")
    if (plan["planID"] != report["planID"] or len(planned) != len(plan["mutations"])
            or len(receipts) != len(manifest_entries)
            or len({entry["file"] for entry in manifest_entries}) != len(receipts)):
        parser.error("Planned points or sealed observations differ")
    args.output.mkdir()
    rows = {}
    for row in report["results"]:
        identifier = row["point"]["id"]
        if row["outcome"] != "killedByAssertion" or (args.ids and identifier not in args.ids):
            continue
        if identifier in rows or not identifier.startswith("mut_") or not identifier[4:].isalnum():
            parser.error("Unexpected or duplicate candidate ID")
        try:
            if row["point"] != planned[identifier] or row["origin"] != "fresh":
                raise ValueError("Result differs from its frozen planned point")
            raw = read_observation(terminal, receipts[identifier])
            check_sealed_assertion(row, raw)
            rows[identifier] = collect(row, terminal.artifacts, args.output / identifier)
        except (OSError, KeyError, ValueError, TypeError, subprocess.SubprocessError) as error:
            rows[identifier] = {"review_questions": [str(error)], "admitted": False}
    if args.ids and set(rows) != set(args.ids):
        parser.error("One or more requested assertion records were absent")
    exported = sum("summary_sha256" in row for row in rows.values())
    receipt = {
        "plan_id": report["planID"],
        "terminal_exit": terminal.exit_code,
        "exported": exported,
        "unavailable": len(rows) - exported,
        "rows": rows,
        "phase_score": None,
    }
    (args.output / "review-index.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps({"exported": exported, "unavailable": len(rows) - exported,
                      "admitted": 0, "phase_score": None}))


if __name__ == "__main__":
    main()
