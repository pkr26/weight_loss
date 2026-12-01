"""Retain digest-bound upstream notices from the declared flat sources."""

import argparse
import bz2
import gzip
from hashlib import sha256
from io import BytesIO
import json
import lzma
import os
from pathlib import Path
import re
import tarfile
import tempfile
import zlib


SOURCE_REPORT = "36478a5c145675f46a89ca74a64dd26d11a29367414bc33393afe9aca616fff1"
ATTEMPTS = "65c8f7e929a634cfd4aaf87e8e1d6e67bca3da85e55e3fd13266734fe18c22ed"
NAR_TOOL = "ac1da667e6b06ede063b16c1b406ee037aa93f7b8f9f3ad620fe95801978a4a2"
NOTICE_NAME = re.compile(r"(?:licen[cs]es?|copying|copyrights?|notices?|patents?)[0-9]*(?:[._-][A-Za-z0-9._-]{1,128})?", re.I)
NOTICE_DIRECTORIES = {"doc", "docs", "license", "licenses"}
PORTABLE_PATH = re.compile(r'[^<>:"/\\|?*]+')
RESERVED_NAMES = re.compile(r"(?:CON|CONIN\$|CONOUT\$|CLOCK\$|PRN|AUX|NUL|COM[0-9]|LPT[0-9])", re.I)
CHUNK = 1024 * 1024
HANDLED_OUTCOMES = {"verified_download", "verified_retained_postgresql_official_archive", "unavailable", "download_digest_mismatch"}
VERIFIED_OUTCOMES = {"verified_download", "verified_retained_postgresql_official_archive"}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def flat_groups(source_report):
    sources = {}
    owners = set()
    owner_paths = set()
    for identifier, row in sorted(source_report["owners"].items()):
        for source in row["sources"]:
            if source.get("state") != "fixed_source_coordinates" or source["hash_mode"] != "flat":
                continue
            require(re.fullmatch(r"[0-9a-f]{64}", source["sha256"]) and len(source["urls"]) == 1,
                    "Unexpected declared flat source")
            record = sources.setdefault(source["deriver"], {"source": source, "owners": []})
            require(record["source"] == source and row["id"] == identifier and identifier not in owners
                    and row["store_path"] not in owner_paths, "Ambiguous or repeated flat source owner")
            owners.add(identifier)
            owner_paths.add(row["store_path"])
            record["owners"].append({key: row[key] for key in ("id", "name", "version", "store_path", "licenses")})
    require(len(sources) == 23 and len(owners) == 28
            and len({record["source"]["sha256"] for record in sources.values()}) == 23,
            "Flat source inventory differs")
    return sources


def attempts_by_deriver(receipt, groups):
    require(receipt["source_report_sha256"] == SOURCE_REPORT, "Acquisition observation describes another source inventory")
    rows = {entry["deriver"]: entry for entry in receipt["results"]}
    require(len(rows) == len(receipt["results"]) and rows.keys() == groups.keys(), "Acquisition observations have missing or duplicate sources")
    for deriver, row in rows.items():
        original = groups[deriver]["source"]
        require(row["sha256"] == original["sha256"] and [row["recorded_url"]] == original["urls"]
                and row["outcome"] in HANDLED_OUTCOMES and isinstance(row["attempts"], list), "Acquisition scope differs")
        succeeded = []
        mismatched = []
        for attempt in row["attempts"]:
            code = attempt["exit"]
            status = attempt["http_status"]
            require(attempt["url"] == row["recorded_url"] and attempt["url"].startswith("https://")
                    and type(code) is int and 0 <= code <= 255
                    and (status is None or type(status) is int and (status == 0 or 100 <= status <= 599)),
                    "Malformed source download observation")
            if code == 0:
                require(status == 200 and type(attempt["body_bytes"]) is int and attempt["body_bytes"] > 0
                        and re.fullmatch(r"[0-9a-f]{64}", attempt["body_sha256"]), "Incomplete source archive receipt")
                if attempt["body_sha256"] == row["sha256"]:
                    succeeded.append(attempt)
                else:
                    mismatched.append(attempt)
            else:
                require("body_sha256" not in attempt and "body_bytes" not in attempt, "Failed source receipt has accepted body fields")
        if row["outcome"] == "verified_retained_postgresql_official_archive":
            require(not row["attempts"] and row["recorded_url"] == "mirror://postgresql/source/v17.6/postgresql-17.6.tar.bz2",
                    "Unexpected retained archive exception")
        elif row["outcome"] == "verified_download":
            require(len(succeeded) == 1 and succeeded == row["attempts"][-1:],
                    "Archive success is not the final matched observation")
        elif row["outcome"] == "download_digest_mismatch":
            require(not succeeded and mismatched, "Archive mismatch lacks a mismatched body observation")
        else:
            require(row["attempts"] and not succeeded and not mismatched, "Unavailability contradicts observed body evidence")
    return rows


def claim_output_path(parts, paths):
    for part in parts:
        require(len(part) <= 255 and all(32 <= ord(char) < 127 for char in part) and PORTABLE_PATH.fullmatch(part)
                and not part.endswith((".", " ")) and not RESERVED_NAMES.fullmatch(part.split(".", 1)[0].rstrip()),
                "Notice archive path is not portable")
    for depth in range(1, len(parts) + 1):
        prefix = parts[:depth]
        key = tuple(part.lower() for part in prefix)
        expected = (prefix, depth < len(parts))
        require(paths.setdefault(key, expected) == expected, "Notice archive file or directory names collide")


def candidate_notices(tree, path_parts):
    entries = {}
    possible = []
    roots = set()
    for member in tree:
        parts = path_parts(member.name)
        require(parts not in entries, "Duplicate file path in release archive")
        entries[parts] = member
        if not parts:
            require(member.isdir(), "Archive root entry is not a directory")
            continue
        roots.add(parts[0])
        if len(parts) <= 3 and NOTICE_NAME.fullmatch(parts[-1]):
            possible.append(parts)
    tree.fileobj.seek(tree.offset)
    require(tree.fileobj.read(1024) == bytes(1024), "Source tar end records are missing")
    for trailing in iter(lambda: tree.fileobj.read(CHUNK), b""):
        require(not trailing.strip(b"\0"), "Source tar has nonpadding data after its end records")
    directory_paths = {parts[:depth] for parts in entries for depth in range(1, len(parts))}
    release_prefix = 1 if len(roots) == 1 and any(len(parts) > 1 for parts in entries) else 0
    result = {}
    skipped = []
    output_paths = {}
    for parts in sorted(possible):
        local = parts[release_prefix:]
        if not (len(local) == 1 or len(local) == 2 and local[0].lower() in NOTICE_DIRECTORIES):
            continue
        name = "/".join(parts)
        for depth in range(len(parts)):
            ancestor = entries.get(parts[:depth])
            require(ancestor is None or ancestor.isdir(), "Notice has a non-directory ancestor")
        member = entries[parts]
        if not member.isfile() or member.sparse is not None or member.size == 0:
            skipped.append({"path": name, "reason": "notice_member_not_regular_nonempty_file"})
            continue
        require(parts not in directory_paths, "Notice file has contradictory archive descendants")
        claim_output_path(parts, output_paths)
        with tree.extractfile(member) as source:
            data = source.read()
        require(len(data) == member.size, "Incomplete notice file bytes")
        result[name] = data
    return result, skipped


def skip_xz_padding(snapshot, data):
    count = 0
    while data:
        unpadded = data.lstrip(b"\0")
        count += len(data) - len(unpadded)
        if unpadded:
            data = unpadded
            break
        data = snapshot.read(CHUNK)
    require(count % 4 == 0, "Invalid XZ stream padding")
    return data

def expand_streams(snapshot, expanded, format_name):
    if format_name == "gzip":
        with gzip.GzipFile(fileobj=snapshot, mode="rb") as source:
            while True:
                try:
                    output = source.read(CHUNK)
                except (EOFError, OSError, zlib.error) as error:
                    raise ValueError("Invalid gzip source stream") from error
                if not output:
                    return
                expanded.write(output)

    data = snapshot.read(CHUNK)
    while data:
        decoder = bz2.BZ2Decompressor() if format_name == "bzip2" else lzma.LZMADecompressor(format=lzma.FORMAT_XZ)
        while not decoder.eof:
            if decoder.needs_input:
                require(data, "Incomplete compressed source stream")
                compressed, data = data, b""
            else:
                compressed = b""
            try:
                output = decoder.decompress(compressed, max_length=CHUNK)
            except (EOFError, OSError, lzma.LZMAError) as error:
                raise ValueError("Invalid compressed source stream") from error
            expanded.write(output)
            if not decoder.eof and decoder.needs_input:
                data = snapshot.read(CHUNK)
        data = decoder.unused_data or snapshot.read(CHUNK)
        if format_name == "xz":
            data = skip_xz_padding(snapshot, data)


def scan_archive(snapshot, path_parts):
    magic = snapshot.read(6)
    snapshot.seek(0)
    encodings = ((b"\x1f\x8b", "gzip"), (b"BZh", "bzip2"), (b"\xfd7zXZ\x00", "xz"))
    format_name = next((name for prefix, name in encodings if magic.startswith(prefix)), None)
    if format_name is None:
        with tarfile.open(fileobj=snapshot, mode="r:") as tree:
            return candidate_notices(tree, path_parts)
    with tempfile.TemporaryFile() as expanded:
        expand_streams(snapshot, expanded, format_name)
        expanded.seek(0)
        with tarfile.open(fileobj=expanded, mode="r:") as tree:
            return candidate_notices(tree, path_parts)


def retain(archive, acquisition, tools):
    if acquisition["outcome"] not in VERIFIED_OUTCOMES:
        require(not archive.exists() and not archive.is_symlink(), "Received archive lacks verified acquisition evidence")
        return {"state": acquisition["outcome"], "notices": [], "skipped": []}, {}
    with tempfile.TemporaryFile() as snapshot:
        with archive.open("rb") as source:
            require(tools["read_digest"](source, snapshot) == acquisition["sha256"], "Retained source archive digest mismatch")
        size = snapshot.tell()
        if acquisition["outcome"] == "verified_download":
            require(size == acquisition["attempts"][-1]["body_bytes"], "Archive size differs from the matched observation")
        snapshot.seek(0)
        try:
            notices, skipped = scan_archive(snapshot, tools["path_parts"])
        except (tarfile.TarError, ValueError, UnicodeError):
            return {"state": "archive_notice_scope_unavailable", "archive_bytes": size, "notices": [], "skipped": []}, {}
    files = {acquisition["sha256"] + "/" + name: data for name, data in notices.items()}
    records = [{"path": name, "artifact_path": acquisition["sha256"] + "/" + name,
                "sha256": sha256(data).hexdigest(), "size": len(data)} for name, data in sorted(notices.items())]
    return {"state": "source_notices_retained" if records else "no_regular_notice_in_scope",
            "archive_bytes": size, "notices": records, "skipped": skipped}, files


def encode_collection(files):
    buffer = BytesIO()
    with gzip.GzipFile(fileobj=buffer, mode="wb", filename="", mtime=0, compresslevel=9) as encoded:
        with tarfile.open(fileobj=encoded, mode="w", format=tarfile.PAX_FORMAT) as archive:
            for name, data in sorted(files.items()):
                member = tarfile.TarInfo(name)
                member.size = len(data)
                member.mode = 0o644
                archive.addfile(member, BytesIO(data))
    return buffer.getvalue()


def collect(evidence, archives):
    parent = evidence.parent
    tool = parent / "P0-05-postgres-nar-content" / "verify.py"
    code = tool.read_bytes()
    require(sha256(code).hexdigest() == NAR_TOOL, "Changed verified evidence reader")
    tools = {"__name__": "p0_reviewed_nar", "__file__": str(tool)}
    exec(compile(code, str(tool), "exec"), tools)
    sources = gzip.decompress((parent / "P0-05-postgres-nix-source-coordinates" / "verification.json.gz").read_bytes())
    require(sha256(sources).hexdigest() == SOURCE_REPORT, "Changed flat source coordinates")
    groups = flat_groups(json.loads(sources))
    receipt = tools["locked_json"](evidence / "download-attempts.json", ATTEMPTS)
    attempts = attempts_by_deriver(receipt, groups)
    files = {}
    packages = {}
    for deriver, group in sorted(groups.items()):
        outcome, selected = retain(archives / group["source"]["sha256"], attempts[deriver], tools)
        packages[deriver] = {**group, "acquisition": attempts[deriver]["outcome"], **outcome}
        files.update(selected)
    collection = encode_collection(files)
    report = {"source_report_sha256": SOURCE_REPORT, "download_attempts_sha256": ATTEMPTS,
              "notice_archive_sha256": sha256(collection).hexdigest(), "notice_archive_bytes": len(collection),
              "flat_sources": len(packages), "owner_rows": 28, "notice_files": len(files), "sources": packages}
    return report, collection


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", required=True, type=Path)
    parser.add_argument("--notices", required=True, type=Path)
    args = parser.parse_args()
    try:
        report, collection = collect(Path(__file__).resolve().parent, args.archives)
        with tempfile.NamedTemporaryFile(dir=args.notices.parent) as pending:
            pending.write(collection)
            pending.flush()
            os.link(pending.name, args.notices)
        print(json.dumps(report, indent=2, sort_keys=True))
    except (OSError, ValueError, KeyError, tarfile.TarError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
