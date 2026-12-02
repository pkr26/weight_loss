"""Verify the NSS source archive, certificate file and license notice bytes."""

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


ACQUISITION = "db52b3606a07763849fddb6a1d403b37831a41272b497e7101ac334bcdece353"
ATTEMPTS = "82f6a416159272e437cc974bc4c762068924c75ec68dab0d308468f8e4bc716f"
INITIAL_ATTEMPTS = "2b9a83393c4a2b5aa372be4d38604fc7a32180c132ce29b32603c02f5ba817a3"
TREE_VERIFY = "ed251a676703d0d93827e5fb1d13c68f084d4b502bdc3349625c1a617f13f694"
SOURCE_TREE = "74b1f324e3a6df8bb91ebd4ba9ee6365d312c9ec5228495f58e74733235e9409"
CERTDATA_SHA256 = "039132bff5179ce57cec5803ba59fe37abe6d0297aeb538c5af27847f0702517"
CERTDATA_BYTES = 1466226
CERTDATA_NOTICE_SHA256 = "4761b1897e063dc5abba6f9cf969508e727acb671416c192bbf07972653f231e"
COPYING_SHA256 = "a20c1a32d1f8102432360b42e932869f7c11c7cdbacf9cac554c422132af47f4"
RELEASE_ROOT = "nss-NSS_3_117_RTM"
CERTDATA_RELATIVE = "lib/ckfw/builtins/certdata.txt"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def acquisition_reader(path):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == ACQUISITION, "Reviewed NSS acquisition differs")
    scope = {"__name__": "p0_reviewed_reader", "__file__": str(path)}
    exec(compile(raw, str(path), "exec"), scope)
    return scope


def timestamp(value):
    result = datetime.fromisoformat(value)
    require(result.tzinfo == timezone.utc and result.isoformat() == value, "NSS acquisition timestamp differs")
    return result


def validate_routes(initial, current, acquisition, recursive_acquire, route, transport):
    for packet in (initial, current):
        require(packet["source_recipe_report_sha256"] == acquisition["SOURCE_REPORT"] and packet["curl_version"] == "8.7.1",
                "NSS acquisition input scope differs")
    require(initial.keys() == {"source_recipe_report_sha256", "curl_version", "source"}
            and current.keys() == {"source_recipe_report_sha256", "curl_version", "original_request", "canonical_wrapper_request"},
            "NSS acquisition receipt fields differ")
    first = initial["source"]
    original = current["original_request"]
    final = current["canonical_wrapper_request"]
    common = {"url", "observed_at_utc", "curl_exit", "http_status", "transfer_bytes", "remote_host", "state"}
    require(first.keys() == common | {"deriver", "nar_sha256", "redirects", "store_path"}
            and original.keys() == common | {"recognized_destination"}
            and final.keys() == route["RECEIPT_FIELDS"] | {"body_bytes", "body_sha256", "effective_url"},
            "NSS source response fields differ")
    for row in (first, original):
        require(row["url"] == acquisition["NSS_ARCHIVE"] and type(row["curl_exit"]) is int and row["curl_exit"] == 0
                and type(row["http_status"]) is int and row["http_status"] == 301
                and type(row["transfer_bytes"]) is int and 0 <= row["transfer_bytes"] <= transport["MAX_SOURCE"]
                and row["remote_host"] == recursive_acquire["HOST"], "NSS original repository redirect differs")
    require(first["state"] == "transfer_unconfirmed" and first["redirects"] == []
            and first["deriver"] == final["deriver"] == acquisition["SOURCE_RECIPE"]
            and first["nar_sha256"] == final["nar_sha256"] == acquisition["SOURCE_SHA256"]
            and first["store_path"] == final["store_path"] == acquisition["SOURCE_PATH"]
            and original["state"] == "repository_transfer_observed"
            and original["recognized_destination"] == final["url"] == acquisition["NSS_CANONICAL_ARCHIVE"]
            and timestamp(first["observed_at_utc"]) < timestamp(original["observed_at_utc"]) < timestamp(final["observed_at_utc"]),
            "NSS original and canonical request identities differ")
    require(route["redirect_host"](final, recursive_acquire) == final["remote_host"]
            and final["effective_url"] == (acquisition["NSS_CODELOAD_ARCHIVE"] if final["redirects"] else acquisition["NSS_CANONICAL_ARCHIVE"])
            and type(final["curl_exit"]) is int and final["curl_exit"] == 0 and type(final["http_status"]) is int and final["http_status"] == 200
            and final["state"] == "archive_observed" and type(final["body_bytes"]) is int and type(final["transfer_bytes"]) is int
            and 0 < final["body_bytes"] == final["transfer_bytes"] <= transport["MAX_SOURCE"]
            and re.fullmatch(r"[0-9a-f]{64}", final["body_sha256"]), "NSS archive response identity differs")
    return final


def read_certificate(tree, entries, root, relative, recursive):
    require(root == RELEASE_ROOT and relative == CERTDATA_RELATIVE, "NSS certificate notice path differs")
    member = entries[recursive["ROOT"] + tuple(relative.split("/"))]
    require(member.isfile() and member.sparse is None and member.size == CERTDATA_BYTES, "NSS certificate file type or size differs")
    with tree.extractfile(member) as stream:
        contents = stream.read(CERTDATA_BYTES + 1)
    require(len(contents) == CERTDATA_BYTES and sha256(contents).hexdigest() == CERTDATA_SHA256, "NSS certificate data differs")
    excerpt = b"".join(contents.splitlines(keepends=True)[1:4])
    require(sha256(excerpt).hexdigest() == CERTDATA_NOTICE_SHA256, "NSS certificate MPL notice differs")
    return {"source_path": root + "/" + relative, "bytes": len(contents), "sha256": CERTDATA_SHA256, "notice_lines": [2, 4]}, excerpt


def verify_tree(body, receipt, source, acquisition, transport, tree_verify, recursive, flat, limits, image):
    descriptor = os.open(body, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, "rb") as stream, tempfile.TemporaryFile() as snapshot, tempfile.TemporaryFile() as expanded:
        metadata = os.fstat(stream.fileno())
        require(stat.S_ISREG(metadata.st_mode) and metadata.st_size == receipt["body_bytes"]
                and transport["bounded_digest"](stream, receipt["body_bytes"], snapshot) == receipt["body_sha256"],
                "NSS upstream archive hash, size or type differs")
        snapshot.seek(0)
        require(snapshot.read(2) == b"\x1f\x8b", "NSS upstream archive is not gzip")
        snapshot.seek(0)
        flat["expand_streams"](snapshot, limits["BoundedOutput"](expanded), "gzip")
        expanded.seek(0)
        with tarfile.open(fileobj=expanded, mode="r:") as tree:
            entries, root, nar = recursive["source_tree"](tree, image)
            tree_verify["check_tar_end"](tree, flat["CHUNK"])
            require(root == RELEASE_ROOT and nar["hash"] == "sha256:" + source["nar_sha256"]
                    and nar["size"] == source["nar_size"], "NSS root-stripped tree differs from the signed source descriptor")
            certificate, excerpt = read_certificate(tree, entries, root, acquisition["CERTDATA"], recursive)
        expanded.seek(0)
        with limits["NoticeArchive"].open(fileobj=expanded, mode="r:") as tree:
            files, skipped = flat["candidate_notices"](tree, image["path_parts"])
    copying = root + "/COPYING"
    require(files.keys() == {copying} and skipped == [] and sha256(files[copying]).hexdigest() == COPYING_SHA256,
            "NSS root notice inventory differs")
    certificate_notice = certificate["source_path"] + ".license"
    files[certificate_notice] = excerpt
    stored = {}
    notices = []
    portable = {}
    for name, data in sorted(files.items()):
        flat["claim_output_path"](tuple(name.split("/")), portable)
        artifact = source["nar_sha256"] + "/" + name
        stored[artifact] = data
        notices.append({"source_path": certificate["source_path"] if name == certificate_notice else name,
                        "artifact_path": artifact, "bytes": len(data), "sha256": sha256(data).hexdigest(),
                        "kind": "verbatim_lines" if name == certificate_notice else "whole_file"})
    return nar, certificate, notices, flat["encode_collection"](stored)


def collect(evidence, archives):
    package = evidence / "P0-05-postgres-nss-source-notice"
    acquisition = acquisition_reader(package / "acquire.py")
    recursive_dir = evidence / "P0-05-postgres-advertised-recursive-notices"
    recursive_acquire = acquisition["acquisition_reader"](recursive_dir / "acquire.py")
    load = recursive_acquire["load_reviewed"]
    route = load(recursive_dir / "verify.py", TREE_VERIFY)
    transport = load(evidence / "P0-05-postgres-advertised-flat-notices" / "acquire.py", recursive_acquire["FLAT_ACQUISITION"])
    limits = load(evidence / "P0-05-postgres-advertised-flat-notices" / "verify.py", route["FLAT_VERIFY"])
    recursive = load(evidence / "P0-05-postgres-recursive-source-notices" / "verify.py", SOURCE_TREE)
    flat = load(evidence / "P0-05-postgres-flat-source-notices" / "verify.py", recursive["NOTICE_TOOL"])
    image = load(evidence / "P0-05-postgres-nar-content" / "verify.py", flat["NAR_TOOL"])
    group = acquisition["target"](evidence)
    initial = acquisition["read_report"](package / "initial-download-attempts.json", INITIAL_ATTEMPTS)
    current = acquisition["read_report"](package / "download-attempts.json", ATTEMPTS)
    receipt = validate_routes(initial, current, acquisition, recursive_acquire, route, transport)
    source = group["signed_source_descriptor"]
    body = archives / acquisition["SOURCE_PATH"].rsplit("/", 1)[1].split("-", 1)[0]
    nar, certificate, notices, encoded = verify_tree(body, receipt, source, acquisition, transport, route, recursive, flat, limits, image)
    return {"source_recipe_report_sha256": acquisition["SOURCE_REPORT"], "initial_acquisition_sha256": INITIAL_ATTEMPTS,
            "acquisition_sha256": ATTEMPTS, "candidate_owner": group["candidate_owner"], "source_recipe": acquisition["SOURCE_RECIPE"],
            "source_store_path": acquisition["SOURCE_PATH"], "unsigned_alternate_recipe": source["advertised_deriver"],
            "actual_nar": nar, "certificate_data": certificate, "notices": notices,
            "notice_archive_sha256": sha256(encoded).hexdigest()}, encoded


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path, required=True)
    parser.add_argument("--notices", type=Path, required=True)
    args = parser.parse_args()
    try:
        require(not os.path.lexists(args.notices), "NSS notice archive already exists")
        report, encoded = collect(Path(__file__).resolve().parents[1], args.archives)
        with tempfile.NamedTemporaryFile(dir=args.notices.parent) as pending:
            pending.write(encoded)
            pending.flush()
            os.fsync(pending.fileno())
            os.link(pending.name, args.notices)
        print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
    except (OSError, EOFError, ValueError, KeyError, TypeError, RecursionError, subprocess.TimeoutExpired, tarfile.TarError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
