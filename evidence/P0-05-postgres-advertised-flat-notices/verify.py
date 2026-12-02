"""Verify the five advertised flat candidate archives and retain their notices."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import lzma
import os
from pathlib import Path
import re
import stat
import tarfile
import tempfile
from urllib.parse import urlsplit


ACQUISITION = "82e13df9ce357b363eb4027cb6f9c92e4995f6ad60a9437169b9d4a217b3723d"
ATTEMPTS = "f78bc2f4d084ca67d840b36dede2c4798b04aca53fe32bf8c2a6dd522c3d9ad7"
MAX_ATTEMPTS = 65536
MAX_EXPANDED = 2 * 1024 * 1024 * 1024
MAX_NOTICE = 4 * 1024 * 1024
MAX_NOTICE_TOTAL = 16 * 1024 * 1024
REQUEST_KEYS = {"store_path", "url", "sha256", "deriver", "observed_at_utc", "curl_exit", "http_status", "transfer_bytes",
                "redirect_count", "remote_host", "state"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def acquisition_reader(path):
    source = path.read_bytes()
    require(sha256(source).hexdigest() == ACQUISITION, "Reviewed source acquisition code differs")
    scope = {"__name__": "p0_reviewed_reader", "__file__": str(path)}
    exec(compile(source, str(path), "exec"), scope)
    return scope


def load_attempts(path):
    with path.open("rb") as source:
        raw = source.read(MAX_ATTEMPTS + 1)
    require(len(raw) <= MAX_ATTEMPTS and sha256(raw).hexdigest() == ATTEMPTS, "Reviewed source acquisition receipt differs")
    return json.loads(raw)


def validate_attempts(packet, groups, acquisition):
    require(isinstance(packet, dict) and packet.keys() == {"source_report_sha256", "curl_version", "sources"}
            and packet["source_report_sha256"] == acquisition["COORDINATES"]
            and isinstance(packet["sources"], list) and len(packet["sources"]) == len(groups) == 5,
            "Source acquisition scope differs")
    version = packet["curl_version"]
    parsed = re.fullmatch(r"([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})", version) if isinstance(version, str) else None
    require(parsed is not None and tuple(map(int, parsed.groups())) >= (8, 4, 0), "Source acquisition curl version differs")
    rows = {}
    for path, row in zip(sorted(groups), packet["sources"]):
        group = groups[path]
        source = group["source"]
        require(REQUEST_KEYS <= row.keys() and row["store_path"] == path and row["url"] == group["url"]
                and row["sha256"] == source["sha256"] and row["deriver"] == source["deriver"], "Source acquisition request differs")
        timestamp = datetime.fromisoformat(row["observed_at_utc"])
        require(timestamp.tzinfo == timezone.utc and timestamp.isoformat() == row["observed_at_utc"], "Source acquisition timestamp differs")
        code, status, size, redirects, remote = (row[key] for key in ("curl_exit", "http_status", "transfer_bytes", "redirect_count", "remote_host"))
        host = urlsplit(group["url"]).hostname
        require(type(redirects) is int and redirects in {0, 1} and (redirects == 0 or host in acquisition["REDIRECTS"]),
                "Source acquisition redirect scope differs")
        allowed = host if redirects == 0 else acquisition["REDIRECTS"][host]
        if code is None:
            require(row.keys() == REQUEST_KEYS | {"transport_error"} and row["state"] == "transfer_unconfirmed"
                    and row["transport_error"] in {"process_timeout", "launch_failed"}
                    and status is None and size is None and remote is None, "Invalid source acquisition process failure")
        else:
            require(type(code) is int and ((status is None and size is None and remote is None)
                    or (type(status) is int and 0 <= status <= 999 and type(size) is int and 0 <= size < 10**12
                        and isinstance(remote, str))), "Malformed source acquisition transport fields")
            if row["state"] == "transfer_unconfirmed":
                require(row.keys() == REQUEST_KEYS, "Unconfirmed transfer claims a source body")
            else:
                require(row.keys() == REQUEST_KEYS | {"body_bytes", "body_sha256"} and code == 0 and status == 200
                        and remote == allowed and type(row["body_bytes"]) is int and 0 < size == row["body_bytes"] <= acquisition["MAX_SOURCE"]
                        and re.fullmatch(r"[0-9a-f]{64}", row["body_sha256"])
                        and row["state"] == ("flat_hash_verified" if row["body_sha256"] == row["sha256"] else "flat_hash_differs"),
                        "Source acquisition body or digest disposition differs")
        rows[path] = row
    return rows


class BoundedOutput:
    def __init__(self, stream):
        self.stream = stream

    def write(self, data):
        require(self.stream.tell() + len(data) <= MAX_EXPANDED, "Expanded source archive exceeds its bound")
        return self.stream.write(data)


class NoticeArchive(tarfile.TarFile):
    notice_bytes = 0

    def extractfile(self, member):
        require(isinstance(member, tarfile.TarInfo) and 0 < member.size <= MAX_NOTICE
                and self.notice_bytes + member.size <= MAX_NOTICE_TOTAL, "Source notice exceeds its byte bound")
        self.notice_bytes += member.size
        return super().extractfile(member)


def notices_from_archive(snapshot, flat, image):
    magic = snapshot.read(6)
    snapshot.seek(0)
    encodings = {b"\x1f\x8b": "gzip", b"BZh": "bzip2", b"\xfd7zXZ\x00": "xz"}
    encoding = next((name for prefix, name in encodings.items() if magic.startswith(prefix)), None)
    require(encoding is not None, "Unexpected advertised source archive encoding")
    with tempfile.TemporaryFile() as expanded:
        flat["expand_streams"](snapshot, BoundedOutput(expanded), encoding)
        expanded.seek(0)
        with NoticeArchive.open(fileobj=expanded, mode="r:") as tree:
            return flat["candidate_notices"](tree, image["path_parts"])


def collect(evidence, archives, packet):
    acquisition = acquisition_reader(evidence / "P0-05-postgres-advertised-flat-notices" / "acquire.py")
    groups, flat, image = acquisition["targets"](evidence)
    attempts = validate_attempts(packet, groups, acquisition)
    result = {}
    notices = {}
    for path, group in sorted(groups.items()):
        attempt = attempts[path]
        digest = group["source"]["sha256"]
        archive = archives / digest
        row = result[path] = {**group, "acquisition": attempt, "notices": [], "skipped": []}
        if attempt["state"] != "flat_hash_verified":
            require(not os.path.lexists(archive), "Unverified source has a retained archive")
            row["state"] = attempt["state"]
            continue
        descriptor = os.open(archive, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(descriptor, "rb") as source, tempfile.TemporaryFile() as snapshot:
            metadata = os.fstat(source.fileno())
            require(stat.S_ISREG(metadata.st_mode) and metadata.st_size == attempt["body_bytes"], "Source archive type or size differs")
            require(acquisition["bounded_digest"](source, attempt["body_bytes"], snapshot) == digest,
                    "Source archive bytes differ")
            snapshot.seek(0)
            try:
                files, skipped = notices_from_archive(snapshot, flat, image)
            except (EOFError, ValueError, tarfile.TarError, lzma.LZMAError):
                row["state"] = "archive_notice_scope_unavailable"
                continue
        for name, data in sorted(files.items()):
            artifact = digest + "/" + name
            notices[artifact] = data
            row["notices"].append({"source_path": name, "artifact_path": artifact, "bytes": len(data), "sha256": sha256(data).hexdigest()})
        row.update({"state": "source_notices_retained" if files else "no_regular_notice_in_scope", "skipped": skipped})
    collection = flat["encode_collection"](notices)
    return {"source_coordinate_report_sha256": acquisition["COORDINATES"], "download_receipt_sha256": ATTEMPTS,
            "source_count": len(result), "notice_count": len(notices), "notice_archive_sha256": sha256(collection).hexdigest(),
            "sources": result}, collection


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path, required=True)
    parser.add_argument("--notices", type=Path, required=True)
    args = parser.parse_args()
    scope = Path(__file__).resolve().parent
    try:
        require(not os.path.lexists(args.notices), "Notice archive destination already exists")
        report, collection = collect(scope.parent, args.archives, load_attempts(scope / "download-attempts.json"))
        with tempfile.NamedTemporaryFile(dir=args.notices.parent) as pending:
            pending.write(collection)
            pending.flush()
            os.fsync(pending.fileno())
            os.link(pending.name, args.notices)
        print(json.dumps(report, sort_keys=True, indent=2, allow_nan=False))
    except (OSError, ValueError, KeyError, TypeError, tarfile.TarError) as error:
        parser.exit(1, f"{error}\n")
    if any(row["state"] != "source_notices_retained" for row in report["sources"].values()):
        parser.exit(2, "Some advertised source notices remain unavailable\n")


if __name__ == "__main__":
    main()
