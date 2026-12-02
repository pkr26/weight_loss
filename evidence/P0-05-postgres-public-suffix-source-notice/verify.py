"""Verify the pinned Public Suffix List source tree and retain its notices."""

import argparse
from base64 import b64decode
from datetime import datetime, timezone
from hashlib import sha256
import json
import lzma
import os
from pathlib import Path
import re
import stat
import subprocess
import tarfile
import tempfile
import zlib


RECIPE_RESULT = "ec561d8a7c331bbaa7eb3d8918135c1553d1253cb28d35fb8030953781434823"
RECIPE_RECEIPT = "af547b4bfc84d1bc68f230ae284bc5a3ff01d48e22f336f918481ec81d0af750"
RECIPE_TOOL = "16bd2fbffa3473903630f3f9c9003493cb42de12e7427a254983abf434597631"
GITHUB_ACQUIRE = "f00ec4f3622548e50f96129de81ab0573b2d4c4d6348f6d555ae2bc6d71839e2"
TREE_VERIFY = "ed251a676703d0d93827e5fb1d13c68f084d4b502bdc3349625c1a617f13f694"
OWNER = "92cb55d5c28753a6"
REVISION = "1ef6d3bc102c85d12e92be54ec0dad8ee990dd5f"
ORIGIN = f"https://github.com/publicsuffix/list/archive/{REVISION}.tar.gz"
ARCHIVE_URL = f"https://codeload.github.com/publicsuffix/list/tar.gz/{REVISION}"
SOURCE_RECIPE = "/nix/store/1hzjdr02jqmjkcg41i5mi3psr8104130-source.drv"
SOURCE_PATH = "/nix/store/kqsf9w1ms8mwsw9lkfialmdnx97g2x6l-source"
SOURCE_SHA = "ad076e9ba5cb81f5f0ce92939de6a41660bcd2d3a694f16b67c0bb75f127952a"
SOURCE_NAR_BYTES = 1464920
DATA_PATH = "public_suffix_list.dat"
LIMIT = 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_bytes(path, limit):
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, "rb") as file:
        metadata = os.fstat(file.fileno())
        require(stat.S_ISREG(metadata.st_mode) and metadata.st_size <= limit, f"Invalid evidence file {path.name}")
        raw = file.read(limit + 1)
    require(len(raw) <= limit, f"Evidence exceeds the size bound for {path.name}")
    return raw


def pinned(path, digest):
    raw = read_bytes(path, LIMIT)
    require(sha256(raw).hexdigest() == digest, f"Reviewed evidence differs for {path.name}")
    return raw


def reviewed(path, digest):
    scope = {"__name__": "p0_reviewed_reader", "__file__": str(path)}
    exec(compile(pinned(path, digest), str(path), "exec"), scope)
    return scope


def target(evidence, acquisition, recursive):
    previous = evidence / "P0-05-postgres-dependency-source-recipes"
    verifier = reviewed(previous / "verify.py", RECIPE_TOOL)
    recipe_tool = verifier["reviewed"](evidence / "P0-05-postgres-advertised-recipe-bytes" / "verify.py", verifier["RECIPE_TOOL"])
    cache = recipe_tool["cache_verifier"](evidence / "P0-05-postgres-cached-recipes" / "verify.py")
    coord = cache["load_reviewed"](evidence / "P0-05-postgres-nix-source-coordinates" / "verify.py", cache["COORD_TOOL"])
    reader = cache["load_reviewed"](evidence / "P0-05-postgres-server-source-notice" / "verify.py", coord["DERIVE_TOOL"])
    report = cache["decode_receipt"](pinned(previous / "verification.json", RECIPE_RESULT))
    owner = report["owners"][OWNER]
    recipe, source = owner["recipe_descriptor"], owner["source_descriptor"]
    coords = owner["declared_coordinates"]
    require(report["response_sha256"] == RECIPE_RECEIPT and owner["id"] == OWNER and owner["active_profile"] is True
            and owner["registered_deriver"] is None and owner["state"] == "recipe_verified"
            and owner["input_reference_state"] == "fixed_source_output_verified" and owner["source_input_label"] == "out"
            and recipe["store_path"] == owner["source_input_recipe"] == SOURCE_RECIPE
            and source["store_path"] == owner["declared_source_path"] == SOURCE_PATH
            and source["nar_sha256"] == source["output_sha256"] == coords["sha256"] == SOURCE_SHA
            and type(source["nar_size"]) is int and source["nar_size"] == SOURCE_NAR_BYTES
            and coords["hash_mode"] == source["hash_mode"] == "recursive" and coords["revision"] == REVISION
            and coords["urls"] == [ORIGIN] and owner["verified_signer"] == cache["CACHE_KEY_ID"],
            "Reviewed Public Suffix List source identity differs")
    cache["verified_signatures"]({SOURCE_RECIPE: recipe, SOURCE_PATH: source},
                                 evidence / "P0-05-postgres-cached-recipes" / "check-signatures.swift")
    responses = cache["decode_receipt"](pinned(previous / "downloads.json", RECIPE_RECEIPT))
    matching = [row for row in responses["observations"] if row["store_path"] == SOURCE_RECIPE]
    require(len(matching) == 1, "Public Suffix List source recipe response differs")
    text = cache["extract_recipe"](b64decode(matching[0]["compressed_base64"], validate=True), recipe, recursive["NarReader"])
    source_recipe = {**owner["fixed_output"], **coords, "deriver": SOURCE_RECIPE,
                     "deriver_sha256": owner["recipe_sha256"], "platform": owner["platform"]}
    acquisition["check_recipes"]({SOURCE_PATH: {"source": source_recipe}}, {SOURCE_RECIPE: text}, coord, reader, recursive)
    return {field: owner[field] for field in ("id", "name", "version", "store_path", "active_profile", "registered_deriver", "candidate_recipe")}


def request(url, body, transport):
    try:
        result = transport["request"](url, body)
    except (OSError, subprocess.TimeoutExpired) as error:
        return {"url": url, "curl_exit": None, "http_status": None, "transfer_bytes": None, "effective_url": None,
                "location": None, "transport_error": "process_timeout" if isinstance(error, subprocess.TimeoutExpired) else "launch_failed"}
    status, size, effective, location = transport["transfer_fields"](result.stdout)
    return {"url": url, "curl_exit": result.returncode, "http_status": status, "transfer_bytes": size,
            "effective_url": effective, "location": location}


def redirected(row, acquisition):
    return (row["url"] == row["effective_url"] == ORIGIN and type(row["curl_exit"]) is int and row["curl_exit"] == 0
            and type(row["http_status"]) is int and row["http_status"] in acquisition["REDIRECT_STATUSES"]
            and type(row["transfer_bytes"]) is int and 0 <= row["transfer_bytes"] <= LIMIT
            and row["location"] == ARCHIVE_URL)


def completed(row, url, transport):
    return (row["url"] == row["effective_url"] == url and type(row["curl_exit"]) is int and row["curl_exit"] == 0
            and type(row["http_status"]) is int and row["http_status"] == 200 and row["location"] == ""
            and type(row["transfer_bytes"]) is int and 0 < row["transfer_bytes"] <= min(LIMIT, transport["MAX_SOURCE"]))


def acquire(directory, acquisition, transport):
    version = transport["curl_version"]()
    directory.mkdir(mode=0o700)
    packet = {"source_recipe_report_sha256": RECIPE_RESULT, "curl_version": version,
              "observed_at_utc": datetime.now(timezone.utc).isoformat(), "requests": [], "state": "transfer_unconfirmed"}
    with tempfile.TemporaryDirectory(dir=directory) as scratch:
        body = Path(scratch) / "origin"
        rows = packet["requests"]
        rows.append(request(ORIGIN, body, transport))
        if redirected(rows[0], acquisition):
            body = Path(scratch) / "archive"
            rows.append(request(ARCHIVE_URL, body, transport))
        row = rows[-1]
        if completed(row, ARCHIVE_URL if len(rows) == 2 else ORIGIN, transport) and body.is_file():
            size = row["transfer_bytes"]
            with body.open("rb") as stream:
                digest = transport["bounded_digest"](stream, size) if os.fstat(stream.fileno()).st_size == size else None
            if digest is not None:
                os.link(body, directory / "archive.tar.gz")
                packet.update({"state": "archive_observed", "body_bytes": size, "body_sha256": digest})
    with (directory / "acquisition.json").open("xb") as receipt:
        receipt.write((json.dumps(packet, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("ascii"))


def validate(packet, acquisition, transport):
    require(isinstance(packet, dict) and packet["source_recipe_report_sha256"] == RECIPE_RESULT,
            "Public Suffix List archive receipt source differs")
    fields = {"source_recipe_report_sha256", "curl_version", "observed_at_utc", "requests", "state"}
    version = re.fullmatch(r"([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})", packet["curl_version"])
    stamp = datetime.fromisoformat(packet["observed_at_utc"])
    require(version is not None and tuple(map(int, version.groups())) >= (8, 4, 0)
            and stamp.tzinfo == timezone.utc and stamp.isoformat() == packet["observed_at_utc"], "Archive receipt transport metadata differs")
    rows = packet["requests"]
    require(isinstance(rows, list) and 1 <= len(rows) <= 2 and rows[0]["url"] == ORIGIN,
            "Public Suffix List archive request inventory differs")
    keys = {"url", "curl_exit", "http_status", "transfer_bytes", "effective_url", "location"}
    for row in rows:
        if row["curl_exit"] is None:
            require(row.keys() == keys | {"transport_error"} and row["transport_error"] in {"launch_failed", "process_timeout"}
                    and all(row[key] is None for key in ("http_status", "transfer_bytes", "effective_url", "location")),
                    "Invalid Public Suffix List process failure")
        else:
            status, size, effective, location = (row[key] for key in ("http_status", "transfer_bytes", "effective_url", "location"))
            require(row.keys() == keys and type(row["curl_exit"]) is int
                    and ((status is size is effective is location is None)
                         or (type(status) is int and 0 <= status <= 999 and type(size) is int and 0 <= size < 10**12
                             and (row["curl_exit"] != 0 or size <= LIMIT)
                             and isinstance(effective, str) and transport["https_host"](effective) is not None and isinstance(location, str))),
                    "Invalid Public Suffix List transfer record")
    require((len(rows) == 2) == redirected(rows[0], acquisition)
            and (len(rows) == 1 or rows[1]["url"] == ARCHIVE_URL), "Public Suffix List redirect differs")
    if packet["state"] == "transfer_unconfirmed":
        require(packet.keys() == fields, "Unconfirmed download claims archive bytes")
        return False
    require(packet.keys() == fields | {"body_bytes", "body_sha256"} and packet["state"] == "archive_observed"
            and completed(rows[-1], ARCHIVE_URL if len(rows) == 2 else ORIGIN, transport)
            and type(packet["body_bytes"]) is int and packet["body_bytes"] == rows[-1]["transfer_bytes"]
            and re.fullmatch(r"[0-9a-f]{64}", packet["body_sha256"]), "Public Suffix List archive transfer is incomplete")
    return True


def source_notices(archive, packet, route, transport, recursive, flat, limits, image):
    descriptor = os.open(archive, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, "rb") as source, tempfile.TemporaryFile() as snapshot, tempfile.TemporaryFile() as expanded:
        metadata = os.fstat(source.fileno())
        require(stat.S_ISREG(metadata.st_mode) and metadata.st_size == packet["body_bytes"] <= LIMIT
                and transport["bounded_digest"](source, packet["body_bytes"], snapshot) == packet["body_sha256"],
                "Public Suffix List archive digest, size or type differs")
        snapshot.seek(0)
        require(snapshot.read(2) == b"\x1f\x8b", "Public Suffix List archive is not gzip")
        snapshot.seek(0)
        flat["expand_streams"](snapshot, limits["BoundedOutput"](expanded), "gzip")
        expanded.seek(0)
        with tarfile.open(fileobj=expanded, mode="r:") as tree:
            entries, root, nar = recursive["source_tree"](tree, image)
            route["check_tar_end"](tree, flat["CHUNK"])
            require(root == "list-" + REVISION and nar == {"hash": "sha256:" + SOURCE_SHA, "size": SOURCE_NAR_BYTES},
                    "Public Suffix List tar root or signed NAR identity differs")
            member = entries[recursive["ROOT"] + (DATA_PATH,)]
            require(member.isfile() and member.sparse is None and 0 < member.size <= LIMIT, "Public Suffix List data type or size differs")
            with tree.extractfile(member) as data:
                contents = data.read(LIMIT + 1)
            require(len(contents) == member.size, "Public Suffix List file is incomplete")
        expanded.seek(0)
        with limits["NoticeArchive"].open(fileobj=expanded, mode="r:") as tree:
            files, skipped = flat["candidate_notices"](tree, image["path_parts"])
    data_path = root + "/" + DATA_PATH
    lines = contents.splitlines(keepends=True)[:3]
    marker = b"".join(lines)
    require(root + "/LICENSE" in files and skipped == [] and b"Mozilla Public License Version 2.0" in files[root + "/LICENSE"]
            and len(lines) == 3 and all(line.startswith(b"// ") for line in lines)
            and marker.startswith(b"// This Source Code Form") and b"mozilla.org/MPL/2.0/" in marker,
            "Public Suffix List MPL notices differ")
    excerpt = data_path + ".license"
    require(excerpt not in files, "Duplicate Public Suffix List notice path")
    files[excerpt] = marker
    proof = {"source_path": data_path, "bytes": len(contents), "sha256": sha256(contents).hexdigest(), "notice_lines": [1, 3]}
    portable, encoded, notices = {}, {}, []
    for path, data in sorted(files.items()):
        flat["claim_output_path"](tuple(path.split("/")), portable)
        artifact = SOURCE_SHA + "/" + path
        encoded[artifact] = data
        notices.append({"source_path": data_path if path == excerpt else path, "artifact_path": artifact,
                        "bytes": len(data), "sha256": sha256(data).hexdigest(),
                        "kind": "verbatim_lines" if path == excerpt else "whole_file"})
    return nar, proof, notices, flat["encode_collection"](encoded)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", required=True, type=Path, help="fresh download directory or retained archive and receipt")
    parser.add_argument("--acquire", action="store_true", help="download the authenticated upstream URL")
    parser.add_argument("--notices", required=True, type=Path, help="new notice TAR path")
    args = parser.parse_args()
    evidence = Path(__file__).resolve().parents[1]
    try:
        require(not os.path.lexists(args.notices), "Public Suffix List notice archive already exists")
        package = evidence / "P0-05-postgres-advertised-recursive-notices"
        acquisition = reviewed(package / "acquire.py", GITHUB_ACQUIRE)
        route = reviewed(package / "verify.py", TREE_VERIFY)
        transport = reviewed(evidence / "P0-05-postgres-advertised-flat-notices" / "acquire.py", acquisition["FLAT_ACQUISITION"])
        transport["MAX_SOURCE"] = min(transport["MAX_SOURCE"], LIMIT)
        limits = reviewed(evidence / "P0-05-postgres-advertised-flat-notices" / "verify.py", route["FLAT_VERIFY"])
        root = reviewed(evidence / "P0-05-postgres-recovered-recursive-notices" / "verify.py", acquisition["ROOT_RECIPE"])
        recursive = reviewed(evidence / "P0-05-postgres-recursive-source-notices" / "verify.py", root["RECURSIVE_TOOL"])
        flat = reviewed(evidence / "P0-05-postgres-flat-source-notices" / "verify.py", recursive["NOTICE_TOOL"])
        image = reviewed(evidence / "P0-05-postgres-nar-content" / "verify.py", flat["NAR_TOOL"])
        owner = target(evidence, acquisition, recursive)
        if args.acquire:
            acquire(args.directory, acquisition, transport)
        raw = read_bytes(args.directory / "acquisition.json", LIMIT)
        packet = json.loads(raw)
        canonical = (json.dumps(packet, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("ascii")
        require(canonical == raw, "Public Suffix List archive receipt is not canonical")
        if not validate(packet, acquisition, transport):
            parser.exit(2, "Public Suffix List archive transfer remains unconfirmed\n")
        nar, source, notices, encoded = source_notices(args.directory / "archive.tar.gz", packet, route, transport, recursive, flat, limits, image)
        with tempfile.NamedTemporaryFile(dir=args.notices.parent) as pending:
            pending.write(encoded)
            pending.flush()
            os.fsync(pending.fileno())
            os.link(pending.name, args.notices)
        print(json.dumps({"source_recipe_report_sha256": RECIPE_RESULT, "acquisition_sha256": sha256(raw).hexdigest(),
                          "candidate_owner": owner, "source_recipe": SOURCE_RECIPE, "source_store_path": SOURCE_PATH,
                          "actual_nar": nar, "list_data": source, "notices": notices, "notice_archive_sha256": sha256(encoded).hexdigest()},
                         indent=2, sort_keys=True, allow_nan=False))
    except (OSError, EOFError, ValueError, KeyError, TypeError, RecursionError, tarfile.TarError, lzma.LZMAError,
            zlib.error, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
