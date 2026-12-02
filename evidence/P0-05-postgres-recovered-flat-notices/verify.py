"""Retain notices from 19 newly reachable fixed-flat PostgreSQL sources."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import json
import lzma
import os
from pathlib import Path
import re
import struct
import tarfile
import tempfile
from urllib.parse import unquote, urlsplit
from zlib import crc32


COORDINATES = "58b68fe3f4483b30c6d465b554d44d195eccf30f0d2dd9cdeb49a81449aadcfd"
ATTEMPTS = "b3e0de136e76e21778df89097aaa6ca3453eaa53c935b5a07d62166049154076"
NOTICE_TOOL = "ad54cb3c13a17acbc4c6be5cae9e3d29bb1711a8cac21a6bdc0da9e7845f10d8"
ORIGIN_TOOL = "0b11aba262c2d22250a6e13e4c7556c64d0e0cd602803092ad62d0f41af381a0"
NIX_PATH = re.compile(r"/nix/store/[0-9abcdfghijklmnpqrsvwxyz]{32}-([A-Za-z0-9+._?=-]+)")
SHA256 = re.compile(r"[0-9a-f]{64}")
MAX_SOURCE = 128 * 1024 * 1024
MIRRORS = {"gnu": "https://ftp.gnu.org/gnu", "gnome": "https://download.gnome.org"}
REDIRECTS = {"github.com": "release-assets.githubusercontent.com", "www.libssh2.org": "libssh2.org", "curl.haxx.se": "curl.se"}
SQLITE_NOTICE = "ad89cf5f9a0ca133418eae187ae954f2805fd3261aa00716642ed93fc7f3892d"
SQLITE_INPUTS = {
    "sqlite3.c": ("ff57e8d0a1572b35c17cab9a7dea34616bc12b6fb8b29acf5cb00b6ecf025149", 35, 40),
    "sqlite3.h": ("4340a24cda7bc436d62459c3c5237f67b9ab716ddca872faf8052d0ce0d97119", 4, 9),
    "shell.c": ("24c01ff9eef7b2416981da1b8e2be535c8ee278d452f72f1f6909ba981451ec0", 22, 27),
}
SQLITE_ARCHIVE = "sqlite-autoconf-3510100.tar.gz"
LIBPSL_ARCHIVE = "libpsl-0.21.5.tar.lz"
UTIL_ARCHIVE = "util-linux-2.41.2.tar.xz"
LIBPSL_CHROMIUM = "libpsl-0.21.5/src/LICENSE.chromium"
LIBPSL_CHROMIUM_HASH = "1d7f52747a9169751cdf2641a8299c0098e9ecdf9429296ffd55bdb14c9ed5b3"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def reviewed_reader(path, digest):
    source = path.read_bytes()
    require(sha256(source).hexdigest() == digest, "Changed reviewed source archive reader")
    result = {"__name__": "p0_reviewed_reader", "__file__": str(path)}
    exec(compile(source, str(path), "exec"), result)
    return result


def flat_sources(report):
    paths = report["new_fixed_output_paths"]
    require(isinstance(paths, list) and len(paths) == 23 and all(isinstance(path, str) and NIX_PATH.fullmatch(path) for path in paths)
            and paths == sorted(set(paths)), "New source output inventory differs")
    new_paths = set(paths)
    groups = {}
    owners = {}
    for identifier, owner in sorted(report["owners"].items()):
        for source in owner["sources"]:
            path = source["path"]
            if path not in new_paths or source.get("hash_mode") != "flat":
                continue
            current = {field: owner[field] for field in ("id", "name", "version", "store_path", "licenses")}
            require(source["state"] == "fixed_source_coordinates" and NIX_PATH.fullmatch(path)
                    and NIX_PATH.fullmatch(source["deriver"]) and source["deriver"].endswith(".drv")
                    and SHA256.fullmatch(source["sha256"]) and owner["id"] == identifier
                    and NIX_PATH.fullmatch(owner["store_path"]) and owners.setdefault(identifier, current) == current,
                    "Invalid recovered flat source identity")
            entry = groups.setdefault(path, {"source": source, "owners": []})
            require(entry["source"] == source and current not in entry["owners"], "Ambiguous flat source owner association")
            entry["owners"].append(current)
    require(len(new_paths) == 23 and len(groups) == 19 and len(owners) == 27
            and len({row["store_path"] for row in owners.values()}) == 27
            and sum(len(row["owners"]) for row in groups.values()) == 28
            and len({row["source"]["sha256"] for row in groups.values()}) == 19, "Flat source inventory differs")
    return groups


def requested_url(origin, usable_origin):
    require(usable_origin(origin), "Unexpected source HTTPS coordinate")
    location = urlsplit(origin)
    require(location.scheme in {"https", "mirror"} and location.hostname and location.netloc == location.hostname
            and not location.query and not location.fragment and location.path.startswith("/")
            and not ({".", ".."} & set(unquote(location.path, errors="strict").split("/")))
            and (location.scheme == "https" or location.hostname in MIRRORS), "Unexpected source HTTPS coordinate")
    return origin if location.scheme == "https" else MIRRORS[location.hostname] + location.path


def verified_attempts(receipt, groups, usable_origin):
    rows = {row["store_path"]: row for row in receipt["sources"]}
    require(receipt["source_report_sha256"] == COORDINATES and rows.keys() == groups.keys()
            and len(rows) == len(receipt["sources"]), "Wrong source acquisition inventory")
    verified = {}
    for path, row in rows.items():
        source = groups[path]["source"]
        attempts = row["attempts"]
        require(row["deriver"] == source["deriver"] and row["sha256"] == source["sha256"]
                and 0 < len(attempts) <= len(source["urls"]), "Wrong source acquisition scope")
        matches = []
        for attempt, origin in zip(attempts, source["urls"]):
            address = requested_url(origin, usable_origin)
            code, status = attempt["curl_exit"], attempt["http_status"]
            redirects, host = attempt["redirect_count"], attempt["remote_host"]
            observed = datetime.fromisoformat(attempt["observed_at_utc"])
            require(attempt["declared_url"] == origin and attempt["url"] == address and observed.tzinfo == timezone.utc
                    and (code is None or type(code) is int and 0 <= code <= 255)
                    and (status is None or type(status) is int and (status == 0 or 100 <= status <= 599))
                    and (redirects is None or type(redirects) is int and 0 <= redirects <= 5), "Malformed source acquisition attempt")
            if code == 0 and status == 200:
                origin_host = urlsplit(address).hostname
                allowed = {origin_host, REDIRECTS.get(origin_host)} if redirects else {origin_host}
                require(isinstance(host, str) and host in allowed and type(redirects) is int
                        and type(attempt["body_bytes"]) is int and 0 < attempt["body_bytes"] <= MAX_SOURCE
                        and SHA256.fullmatch(attempt["body_sha256"]), "Incomplete source body observation")
                if attempt["body_sha256"] == source["sha256"]:
                    matches.append(attempt)
            else:
                require("body_bytes" not in attempt and "body_sha256" not in attempt, "Failed attempt claims a source body")
        require(not matches or matches == attempts[-1:], "Match is not the final source acquisition")
        verified[path] = matches[0] if matches else None
    return rows, verified


def lzip_archive(packed):
    require(26 <= len(packed) <= MAX_SOURCE and packed[:5] == b"LZIP\x01", "Unsupported Lzip member header")
    checksum, expected_size, member_size = struct.unpack("<IQQ", packed[-20:])
    code = packed[5]
    exponent, fraction = code & 31, code >> 5
    require(12 <= exponent <= 26 and (exponent != 12 or fraction == 0) and member_size == len(packed)
            and 0 < expected_size <= MAX_SOURCE, "Unsupported Lzip member dimensions")
    base = 1 << exponent
    filters = [{"id": lzma.FILTER_LZMA1, "dict_size": base - base // 16 * fraction, "lc": 3, "lp": 0, "pb": 2}]
    decoder = lzma.LZMADecompressor(format=lzma.FORMAT_RAW, filters=filters)
    expanded = decoder.decompress(packed[6:-20], max_length=expected_size + 1)
    require(decoder.eof and not decoder.unused_data and len(expanded) == expected_size and crc32(expanded) == checksum,
            "Lzip end marker, CRC32 or expanded size differs")
    return BytesIO(expanded)


def regular_file(archive, name, entries):
    parts = tuple(name.split("/"))
    for depth in range(1, len(parts)):
        parent = entries.get(parts[:depth])
        require(parent is None or parent.isdir(), "Supplemental notice has a non-directory ancestor")
    member = entries[parts]
    require(member.isfile() and member.sparse is None and 0 < member.size <= 16 * 1024 * 1024,
            "Supplemental notice origin is not a bounded regular file")
    require(not any(len(other) > len(parts) and other[:len(parts)] == parts for other in entries),
            "Supplemental notice has child entries")
    with archive.extractfile(member) as source:
        data = source.read()
    require(len(data) == member.size, "Incomplete supplemental notice origin")
    return data


def supplemental_notices(archive, filename, entries):
    if filename == SQLITE_ARCHIVE:
        for name, (digest, start, end) in sorted(SQLITE_INPUTS.items()):
            path = "sqlite-autoconf-3510100/" + name
            content = regular_file(archive, path, entries)
            require(sha256(content).hexdigest() == digest, "SQLite notice origin digest differs")
            excerpt = b"".join(content.splitlines(keepends=True)[start - 1:end])
            require(sha256(excerpt).hexdigest() == SQLITE_NOTICE, "SQLite public-domain excerpt differs")
            yield path + ".notice", excerpt, {"kind": "verbatim_lines", "source_path": path, "source_sha256": digest, "lines": [start, end]}
    elif filename == LIBPSL_ARCHIVE:
        data = regular_file(archive, LIBPSL_CHROMIUM, entries)
        require(sha256(data).hexdigest() == LIBPSL_CHROMIUM_HASH, "Chromium notice origin digest differs")
        yield LIBPSL_CHROMIUM, data, {"kind": "whole_file", "source_path": LIBPSL_CHROMIUM}
    elif filename == UTIL_ARCHIVE:
        names = sorted(name for name in ("/".join(parts) for parts in entries)
                       if re.fullmatch(r"util-linux-2\.41\.2/Documentation/licenses/COPYING\.[A-Za-z0-9.+-]+", name))
        require(len(names) == 10, "util-linux documented license inventory differs")
        for name in names:
            yield name, regular_file(archive, name, entries), {"kind": "whole_file", "source_path": name}


def read_notices(snapshot, filename, flat, tools):
    if filename not in {SQLITE_ARCHIVE, LIBPSL_ARCHIVE, UTIL_ARCHIVE}:
        files, skipped = flat["scan_archive"](snapshot, tools["path_parts"])
        return files, skipped, {name: {"kind": "whole_file", "source_path": name} for name in files}
    with tempfile.TemporaryFile() as expanded:
        if filename == LIBPSL_ARCHIVE:
            stream = lzip_archive(snapshot.read(MAX_SOURCE + 1))
        else:
            flat["expand_streams"](snapshot, expanded, "gzip" if filename == SQLITE_ARCHIVE else "xz")
            expanded.seek(0)
            stream = expanded
        with tarfile.open(fileobj=stream, mode="r:") as archive:
            files, skipped = flat["candidate_notices"](archive, tools["path_parts"])
            metadata = {name: {"kind": "whole_file", "source_path": name} for name in files}
            entries = {tools["path_parts"](member.name): member for member in archive.getmembers()}
            for name, data, details in supplemental_notices(archive, filename, entries):
                require(name not in files, "Supplemental notice duplicates a regular archive notice")
                files[name], metadata[name] = data, details
    return files, skipped, metadata


def collect(evidence, cache):
    parent = evidence.parent
    flat = reviewed_reader(parent / "P0-05-postgres-flat-source-notices" / "verify.py", NOTICE_TOOL)
    tools = reviewed_reader(parent / "P0-05-postgres-nar-content" / "verify.py", flat["NAR_TOOL"])
    coords = reviewed_reader(parent / "P0-05-postgres-nix-source-coordinates" / "verify.py", ORIGIN_TOOL)
    report = tools["locked_json"](parent / "P0-05-postgres-resolved-cache-sources" / "verification.json", COORDINATES)
    groups = flat_sources(report)
    attempts, matched = verified_attempts(tools["locked_json"](evidence / "download-attempts.json", ATTEMPTS), groups, coords["usable_origin"])
    stored, rows = {}, {}
    for path, entry in sorted(groups.items()):
        attempt = matched[path]
        digest = entry["source"]["sha256"]
        record = rows[path] = {**entry, "attempts": attempts[path]["attempts"], "notices": []}
        archive_path = cache / digest
        if attempt is None:
            require(not os.path.lexists(archive_path), "Unverified source cache file")
            record["state"] = "source_download_unverified"
            continue
        require(archive_path.is_file() and not archive_path.is_symlink(), "Source cache entry is not a regular file")
        with tempfile.TemporaryFile() as snapshot, archive_path.open("rb") as archive:
            require(os.fstat(archive.fileno()).st_size == attempt["body_bytes"]
                    and tools["read_digest"](archive, snapshot) == digest and snapshot.tell() == attempt["body_bytes"],
                    "Retained flat source digest or size differs")
            snapshot.seek(0)
            try:
                data, skipped, metadata = read_notices(snapshot, NIX_PATH.fullmatch(path)[1], flat, tools)
                portable = {}
                for name in sorted(data):
                    flat["claim_output_path"](tuple(name.split("/")), portable)
            except (tarfile.TarError, KeyError, ValueError, lzma.LZMAError):
                record["state"] = "archive_notice_scope_unavailable"
                continue
        for name, content in sorted(data.items()):
            target = digest + "/" + name
            stored[target] = content
            record["notices"].append({**metadata[name], "artifact_path": target, "bytes": len(content),
                                       "sha256": sha256(content).hexdigest()})
        record.update({"state": "source_notices_retained" if data else "no_regular_notice_in_scope", "skipped": skipped})
    collection = flat["encode_collection"](stored)
    return {"coordinate_report_sha256": COORDINATES, "download_attempts_sha256": ATTEMPTS, "source_count": len(groups),
            "notice_count": len(stored), "notice_archive_sha256": sha256(collection).hexdigest(), "sources": rows}, collection


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path, required=True)
    parser.add_argument("--notices", type=Path, required=True)
    args = parser.parse_args()
    try:
        report, collection = collect(Path(__file__).resolve().parent, args.archives)
        with tempfile.NamedTemporaryFile(dir=args.notices.parent) as pending:
            pending.write(collection)
            pending.flush()
            os.link(pending.name, args.notices)
        print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
        if any(row["state"] != "source_notices_retained" for row in report["sources"].values()):
            parser.exit(2, "Some flat archive notices remain unavailable\n")
    except (OSError, EOFError, KeyError, ValueError, TypeError, tarfile.TarError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
