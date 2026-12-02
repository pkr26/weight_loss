"""Replay the exact evidence links for the human native assertion assessments."""

import argparse
from collections import Counter
from decimal import Decimal
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
import sys
import zlib


PROVENANCE = "sha256:851b7adcafb9a1c7ca3c77bbd8759ce465ed84d9f67224470c68d394d499a1b6"
PROVENANCE_VERIFIER = "sha256:bf1cb99776eb6873df4b25ed4a45b444ffbb4595ee4d795aeb3874e84c5cc1e0"
LEDGER = "sha256:414ce7f7d288d0367f88a15f5f2d374157d9aad5219d035bba38c20e57b6caaf"
ATTACHMENTS = "sha256:89b9e551bf1fec24892ebab56a8fdf46e4df6920e340aa4c8496bec3b08bb9a0"
MAX_BYTES = 2 * 1024 * 1024
DOUBLED_LABEL = "mut_638abfa2dbee2783"
PRISTINE_GEOMETRY = "pristine-wrap"
NAVIGATION_VIEW = "Sources/NavigationUI/NavigationStudyView.swift"
ASSESSMENTS = {"direct", "diagnostic_only", "needs_focused_retest"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return "sha256:" + sha256(raw).hexdigest()


def encode(record):
    return (json.dumps(record, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n").encode()


def unique_record(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "Duplicate JSON field")
    return result


def decode(raw):
    return json.loads(raw, object_pairs_hook=unique_record)


def read(path):
    require(path.is_file() and path.resolve() == path, f"Expected a regular evidence file at {path}")
    with path.open("rb") as source:
        raw = source.read(MAX_BYTES + 1)
    require(len(raw) <= MAX_BYTES, f"Evidence size exceeds bound for {path.name}")
    if path.suffix == ".gz":
        with gzip.GzipFile(fileobj=BytesIO(raw), mode="rb") as source:
            raw = source.read(MAX_BYTES + 1)
        require(len(raw) <= MAX_BYTES, f"Expanded evidence size exceeds bound for {path.name}")
    return raw


def open_provenance(repository, evidence):
    archive = evidence / "P0-05-native-assertion-provenance"
    verifier = archive / "verify.py"
    raw = read(archive / "verification.json.gz")
    require(digest(raw) == PROVENANCE, "Reviewed assertion provenance differs")
    require(digest(read(verifier)) == PROVENANCE_VERIFIER, "Reviewed provenance verifier differs")
    replayed = subprocess.check_output(
        [sys.executable, "-B", str(verifier), "--repository", str(repository)], timeout=60
    )
    require(replayed == raw, "Assertion provenance no longer reproduces")
    return decode(raw)


def anchor(candidate):
    primary = candidate["primary_assertion"]
    return {
        "mutation_file": candidate["mutation"]["file"],
        "mutation_line": candidate["mutation"]["line"],
        "mutated_source_sha256": candidate["mutation"]["source_after_hash"],
        "sealed_observation_sha256": candidate["sealed_observation_hash"],
        "primary_method": primary["method"],
        "primary_line": primary["source_frames"][0]["line"],
        "test_case_line": primary["source_frames"][-1]["line"],
        "primary_assertion_sha256": digest(encode(primary)),
    }


def attachment_refs(identifier, candidate):
    primary = candidate["primary_assertion"]
    if identifier == DOUBLED_LABEL:
        return [identifier, PRISTINE_GEOMETRY]
    if candidate["mutation"]["file"] == NAVIGATION_VIEW and primary["failure_text"].startswith(
        "failed - Expected visible study control was unavailable:"
    ):
        return [identifier]
    return []


def verify_attachments(attachments, expected):
    require(attachments.keys() == expected.keys(), "Native text attachment inventory differs")
    for identifier, record in attachments.items():
        candidate, primary = expected[identifier]
        pristine = identifier == PRISTINE_GEOMETRY
        name_prefix = ("Doubled End geometry in points_" if candidate == DOUBLED_LABEL
                       else "Study accessibility hierarchy for unavailable control_")
        expected_fields = {
            "artifact_role": "full_pristine_baseline" if pristine else "primary_mutant",
            "mutation_id": None if pristine else candidate,
            "test_identifier": "NavigationStudyUITests/" + primary["method"].split("/")[-1] + "()",
            "sha256": digest(record["text"].encode("utf-8")),
        }
        require(record.keys() == expected_fields.keys() | {"attachment_name", "text"}
                and all(record[field] == value for field, value in expected_fields.items())
                and record["attachment_name"].startswith(name_prefix)
                and record["attachment_name"].endswith(".txt") and record["text"].strip(),
                f"Attachment identity or text differs for {identifier}")


def doubled_geometry(attachments):
    metrics = {}
    number = r"[0-9]+(?:\.[0-9]+)?"
    pattern = (rf"Original End height: ({number})\n"
               rf"Doubled End frame: \({number}, {number}, {number}, ({number})\)\n"
               rf"Visible viewport: (\({number}, {number}, {number}, {number}\))")
    for role, identifier in (("pristine", PRISTINE_GEOMETRY), ("mutant", DOUBLED_LABEL)):
        match = re.fullmatch(pattern, attachments[identifier]["text"])
        require(match is not None, f"Cannot parse {role} doubled-label geometry")
        metrics[role] = match.groups()
    clean_original, clean_doubled, viewport = metrics["pristine"]
    mutant_original, mutant_doubled, mutant_viewport = metrics["mutant"]
    require(viewport == mutant_viewport
            and Decimal(clean_doubled) > Decimal(clean_original) > Decimal(mutant_original) >= Decimal(mutant_doubled),
            "Retained geometry does not establish the height difference")
    return {role: {"original_height": original, "doubled_height": doubled, "viewport": frame}
            for role, (original, doubled, frame) in metrics.items()}


def verify(repository, folder):
    provenance = open_provenance(repository, folder.parent)
    candidates = provenance["candidate_assertion_provenance"]
    ledger_raw = read(folder / "attributions.json")
    ledger = decode(ledger_raw)
    require(ledger.keys() == {"admitted_outcomes", "attributions", "attachment_manifest_sha256", "phase_score", "provenance_sha256"}
            and type(ledger["admitted_outcomes"]) is int and ledger["admitted_outcomes"] == 0
            and ledger["phase_score"] is None and ledger["provenance_sha256"] == PROVENANCE,
            "Attribution is confined to the reviewed campaign with no phase admissions")
    rows = ledger["attributions"]
    require(rows.keys() == candidates.keys() and len(rows) == provenance["assertion_count"] == 59,
            "Every provenance candidate needs exactly one assessment")

    notes = {"classification", "obligation", "causal_path", "evidence_limit"}
    expected_attachments = {}
    for identifier, candidate in candidates.items():
        row = rows[identifier]
        expected_anchor = anchor(candidate)
        refs = attachment_refs(identifier, candidate)
        require(row.keys() == expected_anchor.keys() | notes | {"attachment_ids", "admitted"}
                and all(type(row[key]) is type(value) and row[key] == value for key, value in expected_anchor.items())
                and candidate["admitted"] is row["admitted"] is False and row["attachment_ids"] == refs
                and all(isinstance(row[key], str) and row[key].strip() for key in notes)
                and row["classification"] in ASSESSMENTS,
                f"Missing or mismatched source, assertion or assessment for {identifier}")
        for ref in refs:
            expected_attachments[ref] = (identifier, candidate["primary_assertion"])

    require(digest(ledger_raw) == LEDGER, "Reviewed assessments or class assignments differ")
    attachment_bytes = read(folder / "attachments.json.gz")
    require(digest(attachment_bytes) == ledger["attachment_manifest_sha256"] == ATTACHMENTS,
            "Reviewed native text attachments differ")
    attachments = decode(attachment_bytes)
    verify_attachments(attachments, expected_attachments)
    return {
        "assessment_counts": dict(Counter(row["classification"] for row in rows.values())),
        "candidate_count": len(rows),
        "attachment_count": len(attachments),
        "attachment_manifest_sha256": ATTACHMENTS,
        "ledger_sha256": LEDGER,
        "provenance_sha256": PROVENANCE,
        "doubled_end_geometry": doubled_geometry(attachments),
        "admitted_outcomes": 0,
        "phase_score": None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", type=Path, required=True)
    args = parser.parse_args()
    try:
        repository = args.repository.resolve(strict=True)
        folder = repository / "evidence" / "P0-05-native-assertion-behavior"
        sys.stdout.buffer.write(encode(verify(repository, folder)))
    except (OSError, EOFError, KeyError, TypeError, AttributeError, IndexError, ValueError,
            RecursionError, subprocess.SubprocessError, zlib.error) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
