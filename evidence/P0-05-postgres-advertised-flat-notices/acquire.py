"""Acquire the exact five advertised flat source archives in a private cache."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from urllib.parse import urlsplit


COORDINATES = "d7f06a35daae4ea5520af2a25d3cf8da86e09bb4f1f8309f344aa179a02ce369"
ARCHIVE_READER = "ac49186268c32969166ddd6d6b7cb0f24f1c6959153d8770e9e3cfe0a26a4806"
MAX_SOURCE = 128 * 1024 * 1024
HOSTS = {"busybox.net", "github.com", "mirror.koddos.net"}
REDIRECTS = {"github.com": "release-assets.githubusercontent.com"}
CURL = "/usr/bin/curl"
OUTPUT_FIELDS = "%{response_code} %{size_download}\n%{url_effective}\n%{redirect_url}"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def reviewed_flat(evidence):
    path = evidence / "P0-05-postgres-recovered-flat-notices" / "verify.py"
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == ARCHIVE_READER, "Reviewed flat source reader differs")
    scope = {"__name__": "p0_reviewed_reader", "__file__": str(path)}
    exec(compile(raw, str(path), "exec"), scope)
    return scope


def targets(evidence):
    base = reviewed_flat(evidence)
    coord = base["reviewed_reader"](evidence / "P0-05-postgres-nix-source-coordinates" / "verify.py", base["ORIGIN_TOOL"])
    flat = base["reviewed_reader"](evidence / "P0-05-postgres-flat-source-notices" / "verify.py", base["NOTICE_TOOL"])
    image = base["reviewed_reader"](evidence / "P0-05-postgres-nar-content" / "verify.py", flat["NAR_TOOL"])
    report = image["locked_json"](evidence / "P0-05-postgres-advertised-resolved-sources" / "verification.json", COORDINATES)
    paths = report["new_usable_candidate_paths"]
    require(len(paths) == len(set(paths)) == 25 and paths == sorted(paths), "New advertised source scope differs")
    discovered = {}
    for identifier, owner in sorted(report["owners"].items()):
        for source in owner["candidate_sources"]:
            path = source["path"]
            if path not in paths or source.get("hash_mode") != "flat":
                continue
            require(owner["id"] == identifier and owner["active_profile"] is True and owner["registered_deriver"] is None
                    and source["state"] == "fixed_source_coordinates" and source["present_in_copy_layer"] is False
                    and base["NIX_PATH"].fullmatch(path) and base["NIX_PATH"].fullmatch(source["deriver"])
                    and source["deriver"].endswith(".drv") and base["SHA256"].fullmatch(source["sha256"])
                    and len(source["urls"]) == 1, "Advertised flat source identity differs")
            url = base["requested_url"](source["urls"][0], coord["usable_origin"])
            require(url == source["urls"][0] and urlsplit(url).hostname in HOSTS, "Unexpected declared flat source origin")
            group = discovered.setdefault(path, {"source": source, "url": url, "candidate_owners": []})
            require(group["source"] == source and identifier not in {row["id"] for row in group["candidate_owners"]},
                    "Conflicting flat source declaration")
            group["candidate_owners"].append({key: owner[key] for key in
                                              ("id", "name", "version", "store_path", "registered_deriver", "advertised_recipe")})
    require(len(discovered) == len({entry["source"]["sha256"] for entry in discovered.values()}) == 5
            and sum(len(entry["candidate_owners"]) for entry in discovered.values()) == 7, "Unexpected advertised flat source cohort")
    return discovered, flat, image


def https_host(address):
    if (not address or len(address) > 8192 or "\\" in address or "#" in address
            or not re.fullmatch(r"[!-~]+", address) or re.search(r"%(?![0-9A-Fa-f]{2})", address)):
        return None
    try:
        url = urlsplit(address)
        return url.hostname if url.scheme == "https" and url.netloc == url.hostname and url.path.startswith("/") and not url.fragment else None
    except ValueError:
        return None


def transfer_fields(output):
    try:
        parts = output.decode("ascii").split("\n")
    except UnicodeDecodeError:
        return None, None, None, None
    if len(parts) != 3:
        return None, None, None, None
    line, effective, location = parts
    match = re.fullmatch(r"([0-9]{3}) ([0-9]{1,12})", line)
    remote = https_host(effective)
    if match is None or remote is None:
        return None, None, None, None
    return (*map(int, match.groups()), effective, location)


def curl_version():
    result = subprocess.run([CURL, "-q", "--version"], check=False, capture_output=True, timeout=5, env={"LC_ALL": "C"})
    match = re.match(rb"curl (([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})) ", result.stdout)
    require(result.returncode == 0 and match is not None and tuple(map(int, match.groups()[1:])) >= (8, 4, 0),
            "curl 8.4.0 or newer is required for a bounded source transfer")
    return match[1].decode("ascii")


def request(url, archive):
    return subprocess.run([
        CURL, "-q", "--silent", "--show-error", "--globoff", "--noproxy", "*", "--proto", "=https",
        "--max-time", "110", "--connect-timeout", "10", "--max-filesize", str(MAX_SOURCE),
        "--header", "Accept-Encoding: identity", "--output", str(archive), "--write-out", OUTPUT_FIELDS, "--", url,
    ], check=False, timeout=120, capture_output=True, env={"LC_ALL": "C"})


def bounded_digest(stream, expected, output=None):
    require(type(expected) is int and 0 <= expected <= MAX_SOURCE, "Source body size exceeds its bound")
    digest = sha256()
    remaining = expected
    while remaining:
        requested = min(remaining, 1024 * 1024)
        data = stream.read(requested)
        if not data:
            return None
        require(len(data) <= requested, "Source body read exceeds its bound")
        digest.update(data)
        if output is not None:
            output.write(data)
        remaining -= len(data)
    return None if stream.read(1) else digest.hexdigest()


def acquire(path, group, destination):
    source = group["source"]
    url = group["url"]
    host = urlsplit(url).hostname
    receipt = {"store_path": path, "url": url, "sha256": source["sha256"], "deriver": source["deriver"],
               "observed_at_utc": datetime.now(timezone.utc).isoformat()}
    with tempfile.TemporaryDirectory(dir=destination) as scratch:
        archive = Path(scratch) / "archive"
        redirects = 0
        expected_url = url
        try:
            response = request(url, archive)
            status, size, effective, location = transfer_fields(response.stdout)
            if (response.returncode == 0 and effective == expected_url and status in {301, 302, 303, 307, 308}
                    and host in REDIRECTS and https_host(location) == REDIRECTS[host]):
                redirects = 1
                redirected = Path(scratch) / "redirected"
                expected_url = location
                response = request(location, redirected)
                status, size, effective, _ = transfer_fields(response.stdout)
                archive = redirected
        except (OSError, subprocess.TimeoutExpired) as error:
            return {**receipt, "curl_exit": None, "http_status": None, "transfer_bytes": None, "redirect_count": redirects,
                    "remote_host": None, "state": "transfer_unconfirmed",
                    "transport_error": "process_timeout" if isinstance(error, subprocess.TimeoutExpired) else "launch_failed"}
        remote = https_host(effective) if effective is not None else None
        receipt.update({"curl_exit": response.returncode, "http_status": status, "transfer_bytes": size,
                        "redirect_count": redirects, "remote_host": remote})
        allowed = host if redirects == 0 else REDIRECTS.get(host)
        if (response.returncode != 0 or status != 200 or not size or size > MAX_SOURCE or remote != allowed
                or effective != expected_url or not archive.is_file()):
            return {**receipt, "state": "transfer_unconfirmed"}
        with archive.open("rb") as stream:
            if os.fstat(stream.fileno()).st_size != size:
                return {**receipt, "state": "transfer_unconfirmed"}
            digest = bounded_digest(stream, size)
        if digest is None:
            return {**receipt, "state": "transfer_unconfirmed"}
        receipt.update({"body_bytes": size, "body_sha256": digest, "state": "flat_hash_verified" if digest == source["sha256"] else "flat_hash_differs"})
        if receipt["state"] == "flat_hash_verified":
            os.link(archive, destination / digest)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path, required=True, help="New private directory for the verified archive bodies")
    args = parser.parse_args()
    try:
        groups, _, _ = targets(Path(__file__).resolve().parents[1])
        version = curl_version()
        args.archives.mkdir(mode=0o700)
        with ThreadPoolExecutor(max_workers=3) as workers:
            receipts = list(workers.map(lambda path: acquire(path, groups[path], args.archives), sorted(groups)))
        print(json.dumps({"source_report_sha256": COORDINATES, "curl_version": version, "sources": receipts},
                         indent=2, sort_keys=True, allow_nan=False))
        if any(row["state"] != "flat_hash_verified" for row in receipts):
            parser.exit(2, "Some advertised source transfers remain unverified\n")
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
