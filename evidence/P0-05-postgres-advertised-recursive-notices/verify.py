"""Rebuild canonical NAR hashes and retain notices for twenty candidate sources."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tarfile
import tempfile


ACQUISITION = "f00ec4f3622548e50f96129de81ab0573b2d4c4d6348f6d555ae2bc6d71839e2"
FLAT_VERIFY = "95e9fc78061c01f24fb1c5eb1dc54e92d9e9d30fecbe012e5ecb3791444c9464"
ATTEMPTS = "844adab6705224f8d68cdfc3127d38bdee5857d779ca0a262e25fa93b1bed1de"
INITIAL_ATTEMPTS = "04deef20b9dab00ddf0504eca5c800ba38a28a354edf97cd313cde1f72af51cb"
MAX_ATTEMPTS = 65536
RECEIPT_FIELDS = {"store_path", "url", "nar_sha256", "deriver", "observed_at_utc", "curl_exit", "http_status", "transfer_bytes",
                  "redirects", "remote_host", "state"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def acquisition_reader(path):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == ACQUISITION, "Reviewed recursive acquisition differs")
    module = {"__name__": "p0_reviewed_reader", "__file__": str(path)}
    exec(compile(raw, str(path), "exec"), module)
    return module


def read_attempts(path, digest):
    with path.open("rb") as source:
        raw = source.read(MAX_ATTEMPTS + 1)
    require(len(raw) <= MAX_ATTEMPTS and sha256(raw).hexdigest() == digest, "Reviewed recursive acquisition receipt differs")
    return json.loads(raw)


def redirect_host(row, acquisition):
    hops = row["redirects"]
    require(isinstance(hops, list) and len(hops) <= 2, "Unsupported source redirect route")
    require(all(isinstance(hop, dict) and hop.keys() == {"kind", "http_status"}
                and type(hop["http_status"]) is int and hop["http_status"] in acquisition["REDIRECT_STATUSES"] for hop in hops),
            "Invalid source redirect observation")
    route = [hop["kind"] for hop in hops]
    allowed = ([], ["source_archive"])
    if row["url"] == acquisition["ONETBB_ORIGIN"]:
        allowed += (["repository_transfer"], ["repository_transfer", "source_archive"])
    require(route in allowed and (not route or route[0] != "repository_transfer" or hops[0]["http_status"] == 301),
            "Unsupported source redirect route")
    return acquisition["REDIRECT_HOST"] if route and route[-1] == "source_archive" else acquisition["HOST"]


def validate_attempts(packet, groups, acquisition, transport):
    require(isinstance(packet, dict) and packet.keys() == {"coordinate_report_sha256", "curl_version", "sources"}
            and packet["coordinate_report_sha256"] == acquisition["COORDINATES"]
            and isinstance(packet["sources"], list) and len(packet["sources"]) == len(groups) == 20,
            "Recursive acquisition scope differs")
    version = packet["curl_version"]
    parsed = re.fullmatch(r"([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})", version) if isinstance(version, str) else None
    require(parsed is not None and tuple(map(int, parsed.groups())) >= (8, 4, 0), "Recursive acquisition curl version differs")
    result = {}
    for path, row in zip(sorted(groups), packet["sources"]):
        source = groups[path]["source"]
        require(RECEIPT_FIELDS <= row.keys() and row["store_path"] == path and [row["url"]] == source["urls"]
                and row["nar_sha256"] == source["sha256"] and row["deriver"] == source["deriver"],
                "Recursive acquisition request differs")
        timestamp = datetime.fromisoformat(row["observed_at_utc"])
        require(timestamp.tzinfo == timezone.utc and timestamp.isoformat() == row["observed_at_utc"], "Recursive acquisition timestamp differs")
        remote_host = redirect_host(row, acquisition)
        code, status, size, remote = (row[key] for key in ("curl_exit", "http_status", "transfer_bytes", "remote_host"))
        if code is None:
            require(row.keys() == RECEIPT_FIELDS | {"transport_error"} and row["state"] == "transfer_unconfirmed"
                    and row["transport_error"] in {"process_timeout", "launch_failed"}
                    and status is None and size is None and remote is None, "Invalid recursive acquisition process failure")
        else:
            require(type(code) is int and ((status is None and size is None and remote is None)
                    or (type(status) is int and 0 <= status <= 999 and type(size) is int and 0 <= size < 10**12
                        and isinstance(remote, str))), "Invalid recursive acquisition transport fields")
            if row["state"] == "transfer_unconfirmed":
                require(row.keys() == RECEIPT_FIELDS, "Unconfirmed recursive transfer claims archive bytes")
            else:
                require(row.keys() == RECEIPT_FIELDS | {"body_bytes", "body_sha256"} and row["state"] == "archive_observed"
                        and code == 0 and status == 200 and remote == remote_host and type(row["body_bytes"]) is int
                        and 0 < size == row["body_bytes"] <= transport["MAX_SOURCE"] and re.fullmatch(r"[0-9a-f]{64}", row["body_sha256"]),
                        "Incomplete recursive archive body observation")
        result[path] = row
    return result


def validate_initial(packet, attempts, acquisition, transport):
    require(isinstance(packet, dict) and packet.keys() == {"coordinate_report_sha256", "curl_version", "sources"}
            and packet["coordinate_report_sha256"] == acquisition["COORDINATES"] and packet["curl_version"] == "8.7.1"
            and isinstance(packet["sources"], list) and len(packet["sources"]) == len(attempts) == 20,
            "Initial recursive acquisition scope differs")
    initial_fields = (RECEIPT_FIELDS - {"redirects"}) | {"redirect_count"}
    moves = 0
    for path, row in zip(sorted(attempts), packet["sources"]):
        latest = attempts[path]
        require(initial_fields <= row.keys() and all(row[key] == latest[key] for key in ("store_path", "url", "nar_sha256", "deriver")),
                "Initial recursive acquisition request differs")
        observed = datetime.fromisoformat(row["observed_at_utc"])
        require(observed.tzinfo == timezone.utc and observed.isoformat() == row["observed_at_utc"]
                and observed < datetime.fromisoformat(latest["observed_at_utc"])
                and type(row["redirect_count"]) is int and type(row["curl_exit"]) is int and row["curl_exit"] == 0
                and type(row["http_status"]) is int
                and type(row["transfer_bytes"]) is int and 0 <= row["transfer_bytes"] <= transport["MAX_SOURCE"],
                "Initial recursive acquisition transport fields differ")
        if row["url"] == acquisition["ONETBB_ORIGIN"]:
            require(row.keys() == initial_fields and row["state"] == "transfer_unconfirmed" and row["http_status"] == 301
                    and row["remote_host"] == acquisition["HOST"] and row["redirect_count"] == 0,
                    "Initial oneTBB repository transfer receipt differs")
            moves += 1
        else:
            require(row.keys() == initial_fields | {"body_bytes", "body_sha256"} and row["state"] == "archive_observed"
                    and row["http_status"] == 200 and row["redirect_count"] == 1 and row["remote_host"] == acquisition["REDIRECT_HOST"]
                    and type(row["body_bytes"]) is int and 0 < row["body_bytes"] == row["transfer_bytes"]
                    and re.fullmatch(r"[0-9a-f]{64}", row["body_sha256"]), "Initial source archive response differs")
    require(moves == 1, "Initial oneTBB response is missing")


def check_tar_end(tree, read_bytes):
    tree.fileobj.seek(tree.offset)
    require(tree.fileobj.read(1024) == bytes(1024), "Recursive source tar end records are missing")
    for chunk in iter(lambda: tree.fileobj.read(read_bytes), b""):
        require(not chunk.strip(b"\0"), "Recursive source tar has nonpadding after its end records")


def replay(archive, attempt, expected, transport, recursive, flat, limit, image):
    descriptor = os.open(archive, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, "rb") as source, tempfile.TemporaryFile() as snapshot, tempfile.TemporaryFile() as expanded:
        record = os.fstat(source.fileno())
        require(stat.S_ISREG(record.st_mode) and record.st_size == attempt["body_bytes"]
                and transport["bounded_digest"](source, attempt["body_bytes"], snapshot) == attempt["body_sha256"],
                "Recursive source snapshot digest, size or type differs")
        snapshot.seek(0)
        try:
            require(snapshot.read(2) == b"\x1f\x8b", "Expected gzip recursive source archive")
            snapshot.seek(0)
            flat["expand_streams"](snapshot, limit["BoundedOutput"](expanded), "gzip")
            expanded.seek(0)
            with tarfile.open(fileobj=expanded, mode="r:") as tree:
                _, root, nar = recursive["source_tree"](tree, image)
                check_tar_end(tree, flat["CHUNK"])
        except (OSError, EOFError, ValueError, tarfile.TarError):
            return {"state": "source_archive_scope_unavailable"}, {}
        if nar["hash"] != "sha256:" + expected:
            return {"state": "nar_digest_mismatch", "actual_nar": nar, "archive_root": root}, {}
        proof = {"actual_nar": nar, "archive_root": root}
        try:
            expanded.seek(0)
            with limit["NoticeArchive"].open(fileobj=expanded, mode="r:") as tree:
                files, skipped = flat["candidate_notices"](tree, image["path_parts"])
        except (OSError, EOFError, ValueError, tarfile.TarError):
            return {**proof, "state": "source_notice_scope_unavailable"}, {}
        return {**proof, "state": "source_tree_verified", "skipped": skipped}, files


def collect(evidence, archives, packet, initial_packet):
    acquisition = acquisition_reader(evidence / "P0-05-postgres-advertised-recursive-notices" / "acquire.py")
    groups, transport, recursive, flat, image = acquisition["targets"](evidence)
    limits = acquisition["load_reviewed"](evidence / "P0-05-postgres-advertised-flat-notices" / "verify.py", FLAT_VERIFY)
    attempts = validate_attempts(packet, groups, acquisition, transport)
    validate_initial(initial_packet, attempts, acquisition, transport)
    rows, notices = {}, {}
    for path, group in sorted(groups.items()):
        attempt = attempts[path]
        row = rows[path] = {**group, "acquisition": attempt, "notices": []}
        body = archives / path.rsplit("/", 1)[1].split("-", 1)[0]
        if attempt["state"] != "archive_observed":
            require(not os.path.lexists(body), "Unconfirmed recursive transfer has a retained archive")
            row["state"] = "transfer_unconfirmed"
            continue
        digest = group["source"]["sha256"]
        status, files = replay(body, attempt, digest, transport, recursive, flat, limits, image)
        row.update(status)
        for name, data in sorted(files.items()):
            artifact = digest + "/" + name
            require(artifact not in notices, "Duplicate recursive notice artifact")
            notices[artifact] = data
            row["notices"].append({"source_path": name, "artifact_path": artifact, "bytes": len(data), "sha256": sha256(data).hexdigest()})
    collection = flat["encode_collection"](notices)
    return {"coordinate_report_sha256": acquisition["COORDINATES"], "acquisition_receipt_sha256": ATTEMPTS,
            "initial_acquisition_receipt_sha256": INITIAL_ATTEMPTS,
            "literal_environment_sha256": acquisition["LITERAL_ENV"], "root_strip_sha256": recursive["POST_FETCH"],
            "source_count": len(rows),
            "matched_tree_count": sum(row["state"] in {"source_tree_verified", "source_notice_scope_unavailable"} for row in rows.values()),
            "notice_count": len(notices), "notice_archive_sha256": sha256(collection).hexdigest(), "sources": rows}, collection


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path, required=True)
    parser.add_argument("--notices", type=Path, required=True)
    args = parser.parse_args()
    scope = Path(__file__).resolve().parent
    try:
        require(not os.path.lexists(args.notices), "Recursive notice archive already exists")
        report, collection = collect(scope.parent, args.archives, read_attempts(scope / "download-attempts.json", ATTEMPTS),
                                     read_attempts(scope / "initial-download-attempts.json", INITIAL_ATTEMPTS))
        with tempfile.NamedTemporaryFile(dir=args.notices.parent) as pending:
            pending.write(collection)
            pending.flush()
            os.fsync(pending.fileno())
            os.link(pending.name, args.notices)
        print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired, tarfile.TarError) as error:
        parser.exit(1, f"{error}\n")
    if report["matched_tree_count"] != report["source_count"] or any(not row["notices"] for row in report["sources"].values()):
        parser.exit(2, "Some recursive source trees or notices remain open\n")


if __name__ == "__main__":
    main()
