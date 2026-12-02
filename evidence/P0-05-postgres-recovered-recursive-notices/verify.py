"""Check four recovered PostgreSQL recursive source trees and their notices."""

import argparse
import ast
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile


COORDINATES = "58b68fe3f4483b30c6d465b554d44d195eccf30f0d2dd9cdeb49a81449aadcfd"
RESOLVED_TOOL = "94509292c18a5a723587c3fdb730806c3dfe16479a5c033142a9bb5a07bc9490"
RECURSIVE_TOOL = "74b1f324e3a6df8bb91ebd4ba9ee6365d312c9ec5228495f58e74733235e9409"
ATTEMPTS = "379b800c3d7cde8d685e7db96cb016d9a2df985086e7345c6b15ffe11c6594be"
STORE_PATH = re.compile(r"/nix/store/([0-9abcdfghijklmnpqrsvwxyz]{32})-([A-Za-z0-9+._?=-]+)")
SHA256 = re.compile(r"[0-9a-f]{64}")
FETCHZIP_BUILDER = "/nix/store/q1lr86rzsxxbbqdz8m6bcv94saaz8wlv-bash-5.3p3/bin/bash"
FETCHZIP_ARGUMENTS = ["-e", "/nix/store/l622p70vy8k5sh7y5wizi5f2mic6ynpg-source-stdenv.sh",
                     "/nix/store/m1ixnkgl33ws0gira7zs7mw8bmcp1q99-builder.sh"]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def resolved_reader(path):
    code = path.read_bytes()
    require(sha256(code).hexdigest() == RESOLVED_TOOL, "Changed reviewed source-coordinate implementation")
    result = {"__name__": "p0_reviewed_reader", "__file__": str(path)}
    exec(compile(code, str(path), "exec"), result)
    return result


def recursive_groups(report):
    targets = report["new_fixed_output_paths"]
    require(isinstance(targets, list) and len(targets) == 23 and all(isinstance(path, str) and STORE_PATH.fullmatch(path) for path in targets)
            and targets == sorted(set(targets)), "New source output inventory differs")
    target_paths = set(targets)
    owners, owner_paths, groups = set(), set(), {}
    for identifier, owner in sorted(report["owners"].items()):
        for source in owner["sources"]:
            path = source["path"]
            if path not in target_paths or source.get("hash_mode") != "recursive":
                continue
            require(source["state"] == "fixed_source_coordinates" and source["present_in_copy_layer"] is False
                    and source["output"] == "out" and STORE_PATH.fullmatch(path)[2] == "source"
                    and STORE_PATH.fullmatch(source["deriver"]) and source["deriver"].endswith(".drv")
                    and SHA256.fullmatch(source["sha256"]) and owner["id"] == identifier and identifier not in owners
                    and STORE_PATH.fullmatch(owner["store_path"]) and owner["store_path"] not in owner_paths,
                    "Invalid recursive source or owner identity")
            entry = groups.setdefault(path, {"source": source, "owners": []})
            require(entry["source"] == source, "Conflicting recursive source recipe claims")
            owners.add(identifier)
            owner_paths.add(owner["store_path"])
            entry["owners"].append({field: owner[field] for field in ("id", "name", "version", "store_path", "licenses")})
    require(len(groups) == 4 and len(owners) == 6 and len({row["source"]["sha256"] for row in groups.values()}) == 4,
            "Recursive source inventory differs")
    return groups


def checked_recipes(groups, dependencies, coord, reader, recursive):
    for entry in groups.values():
        source = entry["source"]
        recipe = dependencies[source["deriver"]]
        outputs, _, env, platform = coord["parse_recipe"](recipe, reader)
        attrs = coord["attributes"](env)
        term = ast.parse(recipe.decode("utf-8"), mode="eval").body
        builder, arguments = (ast.literal_eval(field) for field in term.args[4:6])
        supported_hook_names = {"postFetch", "preferHashedMirrors", "preferLocalBuild"}
        unexpected_hooks = {key for key in attrs if key.startswith(("pre", "post", "unpack"))} - supported_hook_names
        require(sha256(recipe).hexdigest() == source["deriver_sha256"] and platform == source["platform"] == "aarch64-linux"
                and outputs == {"out": [source["path"], "r:sha256", source["sha256"]]}
                and set(env) == {"__json", "out"} and env["out"] == source["path"]
                and builder == attrs["builder"] == FETCHZIP_BUILDER and arguments == FETCHZIP_ARGUMENTS
                and all(source.get(field) == value for field, value in coord["fixed_source"](outputs["out"], env).items())
                and attrs["urls"] == source["urls"] and attrs["rev"] == source["revision"] and len(source["urls"]) == 1
                and source["urls"][0].startswith("https://github.com/") and attrs["extension"] == "tar.gz"
                and attrs["stripRoot"] is True and attrs["downloadToTemp"] is True and attrs["executable"] is False
                and attrs["recursiveHash"] is True
                and attrs["patches"] == [] and sha256(attrs["postFetch"].encode()).hexdigest() == recursive["POST_FETCH"]
                and attrs["SSL_CERT_FILE"] == "/no-cert-file.crt" and attrs["env"] == {"SSL_CERT_FILE": attrs["SSL_CERT_FILE"]}
                and attrs["curlOpts"] == "" and attrs["curlOptsList"] == [] and not unexpected_hooks
                and all(key not in attrs for key in ("extraPostFetch", "fetchSubmodules", "forceGit", "dontUnpack")),
                "Unsupported or changed recursive source recipe")


def checked_downloads(receipt, groups):
    rows = {row["store_path"]: row for row in receipt["downloads"]}
    require(receipt["coordinate_report_sha256"] == COORDINATES and rows.keys() == groups.keys()
            and len(rows) == len(receipt["downloads"]), "Recursive download inventory differs")
    for path, row in rows.items():
        source = groups[path]["source"]
        code, http, redirects = row["curl_exit"], row["http_status"], row["redirect_count"]
        timestamp = datetime.fromisoformat(row["observed_at_utc"])
        require(row["deriver"] == source["deriver"] and row["nar_sha256"] == source["sha256"]
                and [row["url"]] == source["urls"] and timestamp.tzinfo == timezone.utc
                and (code is None or type(code) is int and 0 <= code <= 255)
                and (http is None or type(http) is int and (http == 0 or 100 <= http <= 599))
                and (redirects is None or type(redirects) is int and 0 <= redirects <= 5), "Malformed recursive download observation")
        if code == 0 and http == 200:
            require(type(redirects) is int and row["remote_host"] == ("codeload.github.com" if redirects else "github.com")
                    and type(row["body_bytes"]) is int and 0 < row["body_bytes"] <= 64 * 1024**2
                    and SHA256.fullmatch(row["body_sha256"]), "Incomplete recursive source transport observation")
        else:
            require("body_bytes" not in row and "body_sha256" not in row, "Unconfirmed request claims source archive bytes")
    return rows


def collect(evidence, archives):
    parent = evidence.parent
    prior = resolved_reader(parent / "P0-05-postgres-resolved-cache-sources" / "verify.py")
    existing = prior["owner_reader"](parent)
    cache = existing["read_reviewed"](parent / "P0-05-postgres-cached-recipes" / "verify.py", existing["CACHED_TOOL"])
    coord = cache["load_reviewed"](parent / "P0-05-postgres-nix-source-coordinates" / "verify.py", cache["COORD_TOOL"])
    tools = coord["load_reviewed"](parent / "P0-05-postgres-nar-content" / "verify.py", coord["NAR_TOOL"])
    reader = coord["load_reviewed"](parent / "P0-05-postgres-server-source-notice" / "verify.py", coord["DERIVE_TOOL"])
    recursive = coord["load_reviewed"](parent / "P0-05-postgres-recursive-source-notices" / "verify.py", RECURSIVE_TOOL)
    flat = coord["load_reviewed"](parent / "P0-05-postgres-flat-source-notices" / "verify.py", recursive["NOTICE_TOOL"])
    groups = recursive_groups(tools["locked_json"](parent / "P0-05-postgres-resolved-cache-sources" / "verification.json", COORDINATES))
    recipes = prior["authenticated_dependencies"](parent, cache, coord, tools, reader)
    checked_recipes(groups, recipes, coord, reader, recursive)
    downloads = checked_downloads(tools["locked_json"](evidence / "download-attempts.json", ATTEMPTS), groups)
    records, stored = {}, {}
    for path, entry in sorted(groups.items()):
        source = entry["source"]
        download = downloads[path]
        row = records[path] = {**entry, "download": download, "notices": []}
        body = archives / STORE_PATH.fullmatch(path)[1]
        if "body_sha256" not in download:
            require(not os.path.lexists(body), "Unconfirmed recursive cache file exists")
            row["state"] = "source_download_unverified"
            continue
        require(body.is_file() and not body.is_symlink() and body.stat().st_size == download["body_bytes"],
                "Recursive source cache file is not the recorded regular archive")
        status, files, metadata = recursive["replay_tar"](body, download, source["sha256"], entry["owners"][0], tools, flat)
        row.update(status)
        for name, data in sorted(files.items()):
            artifact = source["sha256"] + "/" + name
            stored[artifact] = data
            row["notices"].append({**metadata[name], "artifact_path": artifact, "bytes": len(data), "sha256": sha256(data).hexdigest()})
    collection = flat["encode_collection"](stored)
    return {"coordinate_report_sha256": COORDINATES, "download_attempts_sha256": ATTEMPTS, "source_count": len(groups),
            "verified_tree_count": sum(row["state"] == "source_tree_verified" for row in records.values()),
            "notice_count": len(stored), "notice_archive_sha256": sha256(collection).hexdigest(), "sources": records}, collection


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
        if report["verified_tree_count"] != report["source_count"] or any(not row["notices"] for row in report["sources"].values()):
            parser.exit(2, "Some recursive trees or notices remain unverified\n")
    except (OSError, EOFError, ValueError, KeyError, TypeError, tarfile.TarError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
