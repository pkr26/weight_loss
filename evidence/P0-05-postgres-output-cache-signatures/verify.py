"""Authenticate the retained PostgreSQL Nix output cache descriptors."""

import argparse
from base64 import b64encode
from collections import Counter, defaultdict
from contextlib import closing
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sqlite3
import subprocess
import tempfile


DISCOVERY = "524d146bd53e8cbff284ed5c4159c1ad776e4dd1c2839300ce952ceadd10e5c9"
DISCOVERY_BYTES = 551311
DISCOVERY_GZIP = "4b946b5abcbf296c8b24b61473329084359a2638ddc5799205fb211e460059b8"
DISCOVERY_GZIP_BYTES = 146931
SURVEY = "504bcac13db288755021b4347039561b51c2e0d899f6f475f1c835dde10687bd"
IMAGE_BINDING = "8bc12dd6bb1f21d0c04dbb3742d04c81148b4a5ee2f912b87cbd968a78acf1c3"
KEYS = "c1d72327ad12062e25ea0202184d9649ee9e33d3d5b291f9588207417d6e3447"
DATABASE = "130c25ceb428e0a66a8b865684f6f03a0a465ce759aaee783ff1425345309fc3"
DATABASE_BYTES = 6377472
PRIMARY_SIGNER = {"nixos": "cache.nixos.org-1", "supabase": "nix-postgres-artifacts"}
STORE = "/nix/store/"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pinned_file(path, digest):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == digest, "Changed reviewed signature evidence input")
    return raw


def reviewed_module(path, digest):
    module = {"__name__": "p0_reviewed_reader", "__file__": str(path)}
    exec(compile(pinned_file(path, digest), str(path), "exec"), module)
    return module


def read_discovery(path):
    with path.open("rb") as source:
        compressed = source.read(DISCOVERY_GZIP_BYTES + 1)
    require(len(compressed) == DISCOVERY_GZIP_BYTES and sha256(compressed).hexdigest() == DISCOVERY_GZIP,
            "Reviewed cache archive container differs")
    with gzip.GzipFile(fileobj=BytesIO(compressed), mode="rb") as source:
        raw = source.read(DISCOVERY_BYTES + 1)
    require(len(raw) == DISCOVERY_BYTES and sha256(raw).hexdigest() == DISCOVERY, "Reviewed cache archive bytes differ")
    return raw


def registry(path, binding, path_pattern):
    members = [row for row in binding["image_evidence_members"] if row["path"] == "nix/var/nix/db/db.sqlite"]
    require(len(members) == 1 and members[0]["layer"] == 4 and members[0]["kind"] == "0"
            and members[0]["sha256"] == DATABASE and members[0]["size"] == DATABASE_BYTES,
            "Image registry member binding differs")
    with path.open("rb") as source:
        raw = source.read(DATABASE_BYTES + 1)
    require(len(raw) == DATABASE_BYTES and sha256(raw).hexdigest() == DATABASE, "Original image registry bytes differ")
    with tempfile.TemporaryDirectory() as scratch:
        snapshot = Path(scratch) / "registry.sqlite"
        snapshot.write_bytes(raw)
        with closing(sqlite3.connect(snapshot.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
            require(db.execute("PRAGMA quick_check").fetchall() == [("ok",)], "Image registry integrity check failed")
            rows = db.execute("SELECT path, hash, narSize, deriver, sigs FROM ValidPaths").fetchall()
            links = db.execute("""
                SELECT owner.path, target.path FROM Refs
                JOIN ValidPaths AS owner ON owner.id = Refs.referrer
                JOIN ValidPaths AS target ON target.id = Refs.reference
            """).fetchall()
            require(db.execute("SELECT count(*) FROM Refs").fetchone() == (len(links),), "Image registry reference target is missing")
    require(len(rows) == len({row[0] for row in rows}) == 6677 and len(links) == len(set(links)) == 45462
            and all(path_pattern.fullmatch(row[0]) for row in rows), "Image registry scope differs")
    references = defaultdict(list)
    for owner, target in links:
        references[owner].append(target)
    return {name: {"nar_hash": digest, "nar_size": size, "deriver": deriver or None, "registered_sigs": signatures,
                   "references": sorted(references[name])} for name, digest, size, deriver, signatures in rows}


def archive_rows(report, reader, cache, transport):
    scope = report["owners_by_path"]
    require(report["output_count"] == len(scope) == 126, "Wrong output descriptor scope")
    controls = [(origin, path) for origin, (_, path) in transport["ORIGINS"].items()]
    requests = [(origin, path) for origin in transport["ORIGINS"] for path in sorted(scope)]
    schedule = controls + requests
    rows = report["positive_controls"] + report["observations"]
    require(len(report["positive_controls"]) == 2 and len(rows) == len(schedule) == 254, "Incomplete output descriptor inventory")
    for row, request in zip(rows, schedule):
        receipt = dict(row)
        if receipt.pop("published_descriptor", None) is not None:
            receipt["state"] = "descriptor_present" if "descriptor" in receipt else "descriptor_unrecognized"
        require(reader["observe_descriptor"](receipt, request, scope.get(request[1]), cache, transport) == row,
                "Archived cache response does not replay")
    return rows[:len(controls)], rows[len(controls):]


def fingerprint(fields, references):
    return ";".join(("1", fields["store_path"], fields["nar_hash_nix32"], str(fields["nar_size"]), ",".join(references)))


def prepare(rows, image, scope, cache):
    matches = []
    retained_misses = []
    grouped = defaultdict(list)
    for row in rows:
        origin, path = row["origin"], row["store_path"]
        registered = image.get(path)
        owner = scope.get(path)
        if owner is not None:
            require(registered is not None and owner["nar_hash"] == registered["nar_hash"]
                    and owner["nar_size"] == registered["nar_size"] and registered["deriver"] is None
                    and not registered["registered_sigs"], "Surveyed registry owner differs")
        if row["state"] not in {"registry_nar_match", "descriptor_present"}:
            retained_misses.append({"origin": origin, "store_path": path, "http_status": row["http_status"], "state": row["state"]})
            continue
        control = owner is None
        require((row["state"] == "descriptor_present") == control, "Cache control and image owner scopes overlap")
        fields = row["published_descriptor"]
        references = [STORE + name for name in fields["references"]]
        registry_matches = None
        if registered is not None:
            decoded = "sha256:" + cache["hash_from_nix32"](fields["nar_hash_nix32"]).hex()
            registry_matches = (registered["nar_hash"] == decoded and registered["nar_size"] == fields["nar_size"]
                                and registered["references"] == references)
        message = fingerprint(fields, references)
        row_id = f"{origin}:{path}"
        signers = set()
        for value in fields["signatures"]:
            signer, signature = value.split(":", 1)
            require(signer in PRIMARY_SIGNER.values() and signer not in signers, "Unexpected published signature key")
            signers.add(signer)
            grouped[signer].append((row_id, message, signature))
        require(PRIMARY_SIGNER[origin] in signers, "Expected cache signature is absent")
        matches.append({"id": row_id, "origin": origin, "store_path": path, "positive_control": control,
                        "image_registry_matches": registry_matches, "body_sha256": row["body_sha256"],
                        "fingerprint_sha256": sha256(message.encode("ascii")).hexdigest(),
                        "reference_count": len(references), "self_reference": path in references,
                        "published_deriver_hint": fields["advertised_deriver"], "signers": sorted(signers)})
    return matches, retained_misses, grouped


def signature_verdicts(grouped, public_keys, source, decode):
    require(set(grouped) == set(public_keys) == set(PRIMARY_SIGNER.values()), "Published-key inventory differs")
    controls = {}
    results = {}
    with tempfile.TemporaryDirectory() as scratch:
        work = Path(scratch)
        path = work / "check-signatures.swift"
        path.write_bytes(source)
        for signer, entries in sorted(grouped.items()):
            require(entries and len(entries) == len({identifier for identifier, _, _ in entries}),
                    "Signature request inventory differs")
            _, sample, signature = entries[0]
            fields = sample.split(";")
            variants = []
            for index, name in enumerate(("path", "hash", "size", "references"), start=1):
                changed = list(fields)
                changed[index] += "0"
                variants.append((f"negative:{name}", ";".join(changed), signature))
            other_signer = next(key for key in public_keys if key != signer)
            _, wrong_key_message, wrong_key_signature = grouped[other_signer][0]
            variants.append(("negative:wrong-key", wrong_key_message, wrong_key_signature))
            requests = [{"id": identifier, "message": b64encode(message.encode("ascii")).decode("ascii"), "signature": sig}
                        for identifier, message, sig in entries + variants]
            process = subprocess.run(["/usr/bin/swift", "-module-cache-path", str(work / "modules"), str(path)],
                                     input=json.dumps({"publicKey": public_keys[signer], "requests": requests}).encode("ascii"),
                                     capture_output=True, timeout=90, check=False, env={"LC_ALL": "C"})
            require(process.returncode == 0, "CryptoKit signature verification process failed")
            returned = decode(process.stdout)
            require(isinstance(returned, list) and len(returned) == len(requests)
                    and all(isinstance(item, dict) and item.keys() == {"id", "valid"}
                            and item["id"] == request["id"] and type(item["valid"]) is bool
                            for request, item in zip(requests, returned)), "CryptoKit signature result inventory differs")
            results[signer] = {item["id"]: item["valid"] for item in returned[:len(entries)]}
            controls[signer] = {item["id"]: item["valid"] for item in returned[len(entries):]}
    return results, controls


def verify(evidence, database):
    survey_dir = evidence / "P0-05-postgres-unmatched-output-cache"
    reader = reviewed_module(survey_dir / "discover.py", SURVEY)
    cache = reader["reviewed_cache"](evidence / "P0-05-postgres-cached-recipes" / "verify.py")
    transport = cache["load_reviewed"](evidence / "P0-05-postgres-missing-derivations" / "discover.py", reader["TRANSPORT"])
    closure = evidence / "P0-05-postgres-nix-closure"
    binding = cache["decode_receipt"](pinned_file(closure / "binding.json", IMAGE_BINDING))
    key_evidence = cache["decode_receipt"](pinned_file(closure / "signature-verification.json", KEYS))
    report = cache["decode_receipt"](read_discovery(survey_dir / "observations.json.gz"))
    controls, observations = archive_rows(report, reader, cache, transport)
    image = registry(database, binding, transport["STORE_PATH"])
    matches, misses, grouped = prepare(controls + observations, image, report["owners_by_path"], cache)
    require(len(matches) == 130 and len(misses) == 124 and sum(item["positive_control"] for item in matches) == 2,
            "Unexpected signature verification scope")
    source = pinned_file(evidence / "P0-05-postgres-cached-recipes" / "check-signatures.swift", cache["SIGNATURE_TOOL"])
    proofs, negatives = signature_verdicts(grouped, key_evidence["keys_base64"], source, cache["decode_receipt"])
    for item in matches:
        item["verified_signatures"] = {signer: proofs[signer][item["id"]] for signer in item["signers"]}
    counts = Counter(item["origin"] for item in matches if not item["positive_control"] and item["image_registry_matches"]
                     and all(item["verified_signatures"].values()))
    return {"discovery_sha256": DISCOVERY, "registry_sha256": DATABASE, "key_evidence_sha256": KEYS,
            "signature_checker_sha256": cache["SIGNATURE_TOOL"], "verified_registry_descriptors": dict(counts),
            "descriptors": matches, "lookup_misses": misses, "negative_controls": negatives}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", required=True, type=Path, help="Original locked image Nix registry SQLite file")
    args = parser.parse_args()
    try:
        report = verify(Path(__file__).resolve().parents[1], args.registry)
        print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
    except (OSError, EOFError, ValueError, KeyError, TypeError, sqlite3.Error, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")
    controls = {row["origin"]: row["image_registry_matches"] for row in report["descriptors"] if row["positive_control"]}
    valid = (report["verified_registry_descriptors"] == {"nixos": 125, "supabase": 3}
             and controls == {"nixos": None, "supabase": True}
             and all(all(row["verified_signatures"].values()) for row in report["descriptors"])
             and all(not present for outcomes in report["negative_controls"].values() for present in outcomes.values()))
    if not valid:
        parser.exit(1, "Cache signature or registry validation failed\n")


if __name__ == "__main__":
    main()
