"""Acquire the exact twenty advertised recursive source candidate archives."""

import argparse
import ast
from base64 import b64encode
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile


COORDINATES = "d7f06a35daae4ea5520af2a25d3cf8da86e09bb4f1f8309f344aa179a02ce369"
RESOLVED = "1313f886ae680fa17ab791f1904e599eaf892dc50af638b75a6d9644854a6496"
FLAT_ACQUISITION = "82e13df9ce357b363eb4027cb6f9c92e4995f6ad60a9437169b9d4a217b3723d"
ROOT_RECIPE = "6495544c1d9859ecc43b24e8628d17d8ca797824166b4e7b2fed33dc2934dd18"
HOST = "github.com"
REDIRECT_HOST = "codeload.github.com"
ONETBB_ORIGIN = "https://github.com/oneapi-src/oneTBB/archive/refs/tags/v2022.3.0.tar.gz"
ONETBB_RENAMED = "https://github.com/uxlfoundation/oneTBB/archive/refs/tags/v2022.3.0.tar.gz"
REDIRECT_STATUSES = {301, 302, 303, 307, 308}
FETCHZIP_BUILDER = "/nix/store/4k7jxlgyjib8s3pkdp95rbl36r16qam4-bash-5.3p3/bin/bash"
FETCHZIP_INPUTS = ["/nix/store/l622p70vy8k5sh7y5wizi5f2mic6ynpg-source-stdenv.sh",
                   "/nix/store/w003xwysww5hwn4a759kji6s3157xmrc-builder.sh"]
VARIABLE_ENV = {"out", "outputHash", "outputHashAlgo", "owner", "repo", "rev", "revCustom", "tag", "urls"}
LITERAL_ENV = "c4c23b1c470a39c7f5864801f3c37f1576274873db51dc1c8486d214e0497e35"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_reviewed(path, digest):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == digest, "Reviewed recursive source tool differs")
    module = {"__name__": "p0_reviewed_reader", "__file__": str(path)}
    exec(compile(raw, str(path), "exec"), module)
    return module


def select(report, root_rule, origin, transport):
    paths = report["new_usable_candidate_paths"]
    require(len(paths) == len(set(paths)) == 25 and paths == sorted(paths), "New candidate source inventory differs")
    groups = {}
    owners = set()
    outputs = set()
    for identifier, owner in sorted(report["owners"].items()):
        for source in owner["candidate_sources"]:
            path = source["path"]
            if path not in paths or source.get("hash_mode") != "recursive":
                continue
            key = root_rule["STORE_PATH"].fullmatch(path)
            require(owner["id"] == identifier and identifier not in owners and owner["active_profile"] is True
                    and owner["registered_deriver"] is None and root_rule["STORE_PATH"].fullmatch(owner["store_path"])
                    and owner["store_path"] not in outputs and key is not None and key[2] == "source" and path not in groups
                    and source["state"] == "fixed_source_coordinates" and source["present_in_copy_layer"] is False
                    and source["output"] == "out" and root_rule["STORE_PATH"].fullmatch(source["deriver"])
                    and source["deriver"].endswith(".drv") and root_rule["SHA256"].fullmatch(source["sha256"])
                    and len(source["urls"]) == 1 and origin(source["urls"][0]) and transport["https_host"](source["urls"][0]) == HOST,
                    "Unexpected recursive source candidate identity")
            groups[path] = {"source": source, "candidate_owner": {key: owner[key] for key in
                            ("id", "name", "version", "store_path", "registered_deriver", "advertised_recipe")}}
            owners.add(identifier)
            outputs.add(owner["store_path"])
    require(len(groups) == len({item["source"]["sha256"] for item in groups.values()}) == 20,
            "Recursive candidate source cohort differs")
    return groups


def check_recipes(groups, recipes, coord, reader, recursive):
    for group in groups.values():
        source = group["source"]
        text = recipes[source["deriver"]]
        outputs, _, env, platform = coord["parse_recipe"](text, reader)
        term = ast.parse(text.decode("utf-8"), mode="eval").body
        inputs, builder, arguments = (ast.literal_eval(term.args[index]) for index in (2, 4, 5))
        stable = {key: value for key, value in env.items() if key not in VARIABLE_ENV}
        envelope = json.dumps(stable, sort_keys=True, separators=(",", ":")).encode("ascii")
        tag = env.get("tag")
        revision = "refs/tags/" + tag if tag is not None else env.get("revCustom")
        folder = re.compile(r"[A-Za-z0-9._-]+")
        output_hash = "sha256-" + b64encode(bytes.fromhex(source["sha256"])).decode("ascii")
        require(sha256(text).hexdigest() == source["deriver_sha256"] and platform == source["platform"] == "aarch64-linux"
                and outputs == {"out": [source["path"], "r:sha256", source["sha256"]]} and env["out"] == source["path"]
                and builder == env["builder"] == FETCHZIP_BUILDER and inputs == FETCHZIP_INPUTS
                and arguments == ["-e", *FETCHZIP_INPUTS] and sha256(envelope).hexdigest() == LITERAL_ENV
                and env["stripRoot"] == env["downloadToTemp"] == env["recursiveHash"] == "1"
                and env["executable"] == env["patches"] == env["curlOpts"] == env["curlOptsList"] == ""
                and sha256(env["postFetch"].encode()).hexdigest() == recursive["POST_FETCH"] == source["post_fetch_sha256"]
                and ("tag" in env) != ("revCustom" in env) and revision == env["rev"] == source["revision"]
                and env.get("outputHashAlgo", "sha256") == "sha256" and env["outputHash"] == output_hash
                and folder.fullmatch(env["owner"]) and folder.fullmatch(env["repo"])
                and source["urls"] == [env["urls"]] == [f"https://github.com/{env['owner']}/{env['repo']}/archive/{revision}.tar.gz"]
                and all(source.get(key) == value for key, value in coord["fixed_source"](outputs["out"], env).items()),
                "Unsupported or changed advertised recursive source recipe")


def targets(evidence):
    resolver = load_reviewed(evidence / "P0-05-postgres-advertised-resolved-sources" / "verify.py", RESOLVED)
    root_rule = load_reviewed(evidence / "P0-05-postgres-recovered-recursive-notices" / "verify.py", ROOT_RECIPE)
    transport = load_reviewed(evidence / "P0-05-postgres-advertised-flat-notices" / "acquire.py", FLAT_ACQUISITION)
    flat_owner = transport["reviewed_flat"](evidence)
    cache = flat_owner["reviewed_reader"](evidence / "P0-05-postgres-cached-recipes" / "verify.py",
                                          "2db506876ce91c056b32c8cc5a64fd34fb31dd0041f692a6cb0547498ceb222b")
    coord = cache["load_reviewed"](evidence / "P0-05-postgres-nix-source-coordinates" / "verify.py", cache["COORD_TOOL"])
    image = cache["load_reviewed"](evidence / "P0-05-postgres-nar-content" / "verify.py", coord["NAR_TOOL"])
    reader = cache["load_reviewed"](evidence / "P0-05-postgres-server-source-notice" / "verify.py", coord["DERIVE_TOOL"])
    recursive = cache["load_reviewed"](evidence / "P0-05-postgres-recursive-source-notices" / "verify.py", root_rule["RECURSIVE_TOOL"])
    flat = cache["load_reviewed"](evidence / "P0-05-postgres-flat-source-notices" / "verify.py", recursive["NOTICE_TOOL"])
    cache_transport = cache["load_reviewed"](evidence / "P0-05-postgres-missing-derivations" / "discover.py", cache["DISCOVERY_TOOL"])
    report = image["locked_json"](evidence / "P0-05-postgres-advertised-resolved-sources" / "verification.json", COORDINATES)
    groups = select(report, root_rule, coord["usable_origin"], transport)
    recipes, _ = resolver["direct_recipes"](evidence, cache, coord, image, reader, cache_transport)
    check_recipes(groups, recipes, coord, reader, recursive)
    return groups, transport, recursive, flat, image


def acquire(path, group, destination, transport):
    source = group["source"]
    url = source["urls"][0]
    receipt = {"store_path": path, "url": url, "nar_sha256": source["sha256"], "deriver": source["deriver"],
               "observed_at_utc": datetime.now(timezone.utc).isoformat()}
    redirects = []
    expected_url = url
    with tempfile.TemporaryDirectory(dir=destination) as scratch:
        try:
            for hop in range(3):
                body = Path(scratch) / f"archive-{hop}"
                result = transport["request"](expected_url, body)
                status, size, effective, location = transport["transfer_fields"](result.stdout)
                if (result.returncode != 0 or status not in REDIRECT_STATUSES or effective != expected_url
                        or transport["https_host"](effective) != HOST or hop == 2):
                    break
                if expected_url == ONETBB_ORIGIN and location == ONETBB_RENAMED and status == 301:
                    kind = "repository_transfer"
                elif transport["https_host"](location) == REDIRECT_HOST:
                    kind = "source_archive"
                else:
                    break
                redirects.append({"kind": kind, "http_status": status})
                expected_url = location
        except (OSError, subprocess.TimeoutExpired) as error:
            return {**receipt, "curl_exit": None, "http_status": None, "transfer_bytes": None, "redirects": redirects,
                    "remote_host": None, "state": "transfer_unconfirmed",
                    "transport_error": "process_timeout" if isinstance(error, subprocess.TimeoutExpired) else "launch_failed"}
        remote = transport["https_host"](effective) if effective is not None else None
        receipt.update({"curl_exit": result.returncode, "http_status": status, "transfer_bytes": size,
                        "redirects": redirects, "remote_host": remote})
        download_host = REDIRECT_HOST if redirects and redirects[-1]["kind"] == "source_archive" else HOST
        if (result.returncode != 0 or status != 200 or not size or size > transport["MAX_SOURCE"] or effective != expected_url
                or remote != download_host or not body.is_file()):
            return {**receipt, "state": "transfer_unconfirmed"}
        with body.open("rb") as stream:
            if os.fstat(stream.fileno()).st_size != size:
                return {**receipt, "state": "transfer_unconfirmed"}
            digest = transport["bounded_digest"](stream, size)
        if digest is None:
            return {**receipt, "state": "transfer_unconfirmed"}
        os.link(body, destination / path.split("/")[-1].split("-", 1)[0])
        return {**receipt, "body_bytes": size, "body_sha256": digest, "state": "archive_observed"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path, required=True)
    args = parser.parse_args()
    try:
        groups, transport, _, _, _ = targets(Path(__file__).resolve().parents[1])
        version = transport["curl_version"]()
        args.archives.mkdir(mode=0o700)
        with ThreadPoolExecutor(max_workers=4) as workers:
            receipts = list(workers.map(lambda path: acquire(path, groups[path], args.archives, transport), sorted(groups)))
        print(json.dumps({"coordinate_report_sha256": COORDINATES, "curl_version": version, "sources": receipts},
                         indent=2, sort_keys=True, allow_nan=False))
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")
    if any(row["state"] != "archive_observed" for row in receipts):
        parser.exit(2, "Some recursive candidate archives remain unobserved\n")


if __name__ == "__main__":
    main()
