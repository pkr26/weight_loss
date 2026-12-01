"""Identify evidence gaps after the runner exits. Produces no mutation score."""
import argparse
from collections import Counter
import json
from pathlib import Path

from native_terminal_inputs import digest, open_terminal_run, read_json, read_observation


def indexed(rows, key, errors, label):
    result = {}
    for row in rows:
        name = key(row)
        if name in result:
            errors.append(f"Duplicate {label} ID {name}")
        result[name] = row
    return result


def reconcile(args):
    terminal = open_terminal_run(args.run)
    plan = read_json(terminal.root / "plan.json")
    report = terminal.report
    manifest = terminal.manifest
    verification = read_json(terminal.root / "terminal-verification.json")
    errors = []
    planned = indexed(plan["mutations"], lambda row: row["id"], errors, "plan")
    observed = indexed(report["results"], lambda row: row["point"]["id"], errors, "result")
    receipts = indexed(manifest["entries"], lambda row: row["mutationID"], errors, "archive")
    missing_results = sorted(planned.keys() - observed.keys())
    missing_receipts = sorted(planned.keys() - receipts.keys())
    if missing_results or missing_receipts:
        errors.append("At least one planned ID has no terminal result or receipt")
    if (observed.keys() | receipts.keys()) - planned.keys():
        errors.append("A terminal result or receipt has an unplanned ID")
    if plan["skipped"] or report.get("interruption"):
        errors.append("The planned inventory was skipped or interrupted")
    plan_id = plan["planID"]
    if any(record["planID"] != plan_id for record in (report, manifest, verification)):
        errors.append("A result, manifest or verification refers to a different plan")

    baseline = report["baseline"]
    counts = baseline["testSummary"]
    if (not baseline["passed"] or counts["total"] != args.expected_baseline_tests
            or counts["passed"] != args.expected_baseline_tests or counts["failed"] != 0):
        errors.append("The engine baseline did not pass its entire expected roster")
    archive = report["evidenceArchive"]
    if (archive["manifestHash"] != digest(terminal.archive / "manifest.json") or archive["runID"] != manifest["runID"]
            or archive["entryCount"] != len(receipts)):
        errors.append("The report and sealed archive do not match")
    observation_filenames = {entry["file"] for entry in receipts.values()}
    if len(observation_filenames) != len(receipts):
        errors.append("Multiple mutations share one raw observation filename")
    for identifier, entry in receipts.items():
        try:
            read_observation(terminal, entry)
        except (OSError, ValueError, KeyError, TypeError) as error:
            errors.append(f"Unresolved raw observation for {identifier}: {error}")
    for identifier in planned.keys() & observed.keys():
        result = observed[identifier]
        if (result["point"] != planned[identifier] or result["origin"] != "fresh"
                or result["mutationRef"]["mutationID"] != identifier):
            errors.append(f"The outcome is not a fresh observation for the exact point {identifier}")

    tier = verification.get("tierB", {})
    if (verification.get("tierBPerformed") is not True
            or verification.get("planSupplied") is not True
            or verification.get("resultCount") != len(observed)
            or tier.get("runID") != manifest["runID"]
            or verification.get("fullEvidenceReverified") is not True
            or tier.get("reverifiedCount") != len(planned)
            or tier.get("matchedCount") != len(planned)
            or any(tier.get(key) != 0 for key in (
                "archiveProblemCount", "mismatchedCount", "notVerifiableCount"))):
        errors.append("Tier B does not substantiate every planned observation")
    if (verification.get("passed") is not True or verification.get("complete") is not True
            or verification.get("tierAComplete") is not True):
        errors.append("Verifier reports incomplete or failed checks that need explicit review")
    integrity = report["integrity"]
    if (integrity["violations"] or integrity["planned"] != len(planned)
            or integrity["reported"] != len(observed)):
        errors.append("The runner reported integrity violations or mismatching counts")
    if terminal.cleanup_exit != 0:
        errors.append("Owned simulator cleanup remains unresolved")

    counts_by_outcome = Counter(row["outcome"] for row in observed.values())
    return {
        "plan_id": plan_id,
        "terminal_exit": terminal.exit_code,
        "cleanup_exit": terminal.cleanup_exit,
        "verifier_flags": {name: verification.get(name) for name in (
            "passed", "complete", "tierAComplete", "tierBPerformed", "fullEvidenceReverified")},
        "pending_tier_a_checks": [
            item for item in verification.get("checks", []) if item.get("status") != "pass"
        ],
        "planned": len(planned),
        "observed": len(observed),
        "missing_result_ids": missing_results,
        "missing_archive_ids": missing_receipts,
        "raw_outcomes": dict(sorted(counts_by_outcome.items())),
        "integrity_errors": errors,
        "assertion_provenance_review_pending": True,
        "phase_score": None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", required=True, type=Path)
    parser.add_argument("--expected-baseline-tests", required=True, type=int)
    args = parser.parse_args()
    try:
        result = reconcile(args)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"Cannot reconcile sealed evidence: {error}\n")
    print(json.dumps(result, indent=2))
    return 1 if result["integrity_errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
