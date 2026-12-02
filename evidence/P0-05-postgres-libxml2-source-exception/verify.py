"""Verify one exact libxml2 origin against the authenticated PostgreSQL recipe."""

import argparse
import ast
from datetime import datetime, timezone
import gzip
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
FETCHZIP_TOOL = "6495544c1d9859ecc43b24e8628d17d8ca797824166b4e7b2fed33dc2934dd18"
PROBES = "c6bb2c625aa3ad30fed45e09857d11a3177541c94807a08f362ca2df63e47029"
SOURCE = "/nix/store/nxyy87gihi51ji4xvrjkg9d57qnb7hnk-source"
RECIPE = "/nix/store/7mclz9l3b9jc5b8fkw0m6mvcbsgnfrc9-source.drv"
RECIPE_SHA256 = "dae76a95e4c8cffbc08d01b7eba4b22f1b59bbf48dbab8a6c1a0a60755276c40"
NAR_SHA256 = "1547d832ae714f68bcf09748c3d3ad4a87eb6942f7ca3b32395ba777e99f24a4"
POST_FETCH = "2a5e47dee2b004b164058e50231964ef5dc21aac62866e760da16dc9fa0d70bf"
ORIGIN = "https://gitlab.gnome.org/api/v4/projects/GNOME%2Flibxml2/repository/archive.tar.gz?sha=refs%2Ftags%2Fv2.15.1"
NARINFO_URL = "https://cache.nixos.org/nxyy87gihi51ji4xvrjkg9d57qnb7hnk.narinfo"
CACHE_DERIVER = "/nix/store/az5akmzxgqfjzh1pksm030b77yb1glms-source.drv"
NOTICE = "libxml2-v2.15.1/Copyright"
FIXED_SCOPE = {"state": "fixed_hash_without_safe_origin", "hash_mode": "recursive", "sha256": NAR_SHA256}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def resolved_reader(evidence):
    path = evidence / "P0-05-postgres-resolved-cache-sources" / "verify.py"
    source = path.read_bytes()
    require(sha256(source).hexdigest() == RESOLVED_TOOL, "Changed reviewed coordinate reader")
    result = {"__name__": "p0_reviewed_reader", "__file__": str(path)}
    exec(compile(source, str(path), "exec"), result)
    return result


def owner_scope(report, store_path):
    owners = {}
    for identifier, owner in report["owners"].items():
        for source in owner["sources"]:
            if source["path"] != SOURCE:
                continue
            require(owner["id"] == identifier and identifier not in owners and owner["active_profile"] is True
                    and owner["name"] == "libxml2" and owner["version"] == "2.15.1" and store_path.fullmatch(owner["store_path"])
                    and source["deriver"] == RECIPE and source["deriver_sha256"] == RECIPE_SHA256
                    and source["output"] == "out" and source["platform"] == "aarch64-linux" and source["present_in_copy_layer"] is False
                    and all(source[key] == value for key, value in FIXED_SCOPE.items()), "Libxml2 owner or recipe scope differs")
            owners[identifier] = {field: owner[field] for field in ("id", "name", "version", "store_path", "licenses")}
    require(len(owners) == len({row["store_path"] for row in owners.values()}) == 3, "Libxml2 owner inventory differs")
    return owners


def checked_recipe(raw, coord, reader, fetchzip):
    require(sha256(raw).hexdigest() == RECIPE_SHA256, "Authenticated libxml2 recipe hash differs")
    outputs, _, env, platform = coord["parse_recipe"](raw, reader)
    attrs = coord["attributes"](env)
    term = ast.parse(raw.decode("utf-8"), mode="eval").body
    builder, arguments = (ast.literal_eval(field) for field in term.args[4:6])
    known_hooks = {"postFetch", "preferHashedMirrors", "preferLocalBuild"}
    unsupported = {key for key in attrs if key.startswith(("pre", "post", "unpack"))} - known_hooks
    require(outputs == {"out": [SOURCE, "r:sha256", NAR_SHA256]} and platform == "aarch64-linux"
            and set(env) == {"__json", "out"} and env["out"] == SOURCE
            and builder == attrs["builder"] == fetchzip["FETCHZIP_BUILDER"] and arguments == fetchzip["FETCHZIP_ARGUMENTS"]
            and coord["fixed_source"](outputs["out"], env) == FIXED_SCOPE and attrs["urls"] == [ORIGIN] and "url" not in attrs
            and attrs["stripRoot"] is True and attrs["downloadToTemp"] is True and attrs["executable"] is False
            and attrs["recursiveHash"] is True and attrs["patches"] == [] and attrs["curlOpts"] == "" and attrs["curlOptsList"] == []
            and attrs["SSL_CERT_FILE"] == "/no-cert-file.crt" and attrs["env"] == {"SSL_CERT_FILE": attrs["SSL_CERT_FILE"]}
            and not unsupported and all(key not in attrs for key in ("extraPostFetch", "fetchSubmodules", "forceGit", "dontUnpack", "extension", "rev"))
            and sha256(attrs["postFetch"].encode("utf-8")).hexdigest() == POST_FETCH,
            "Libxml2 fetchzip recipe does not match the bounded exception")


def checked_probes(probes):
    sources = {"declared_archive": (ORIGIN, "gitlab.gnome.org", "application/octet-stream", 2952695, 1),
               "nixos_narinfo": (NARINFO_URL, "cache.nixos.org", "text/x-nix-narinfo", 572, 0)}
    require(probes.keys() == sources.keys(), "Libxml2 transport scope differs")
    for name, (url, host, content_type, size, redirects) in sources.items():
        row = probes[name]
        stamp = datetime.fromisoformat(row["observed_at_utc"])
        require(row["url"] == url and row["remote_host"] == host and row["content_type"] == content_type
                and type(row["curl_exit"]) is int and row["curl_exit"] == 0 and type(row["http_status"]) is int
                and row["http_status"] == 200 and type(row["redirect_count"]) is int and row["redirect_count"] == redirects
                and type(row["body_bytes"]) is int and row["body_bytes"] == size and stamp.tzinfo == timezone.utc
                and re.fullmatch(r"[0-9a-f]{64}", row["body_sha256"]), "Libxml2 transport observation differs")


def signed_descriptor(raw, actual, cache, transport):
    fields = transport["descriptor_fields"](raw, SOURCE)
    require(fields is not None, "Unrecognized libxml2 cache descriptor")
    nar_hash = "sha256:" + cache["nix32"](bytes.fromhex(NAR_SHA256))
    require(fields["nar_hash_nix32"] == nar_hash and fields["nar_size"] == actual["size"] and fields["reference_count"] == 0
            and actual["hash"] == "sha256:" + NAR_SHA256, "Signed cache tree differs from the declared archive")
    parsed = dict(line.split(": ", 1) for line in raw.decode("ascii").splitlines())
    signer, _, signature = parsed["Sig"].partition(":")
    require(sum(line.startswith(b"Sig: ") for line in raw.splitlines()) == 1 and signer == cache["CACHE_KEY_ID"]
            and parsed["CA"] == "fixed:r:" + nar_hash and parsed["References"] == ""
            and "/nix/store/" + parsed["Deriver"] == CACHE_DERIVER, "Invalid cache origin details")
    fingerprint = ";".join(("1", SOURCE, nar_hash, str(actual["size"]), ""))
    candidate = {"store_path": SOURCE, "signature": signature, "fingerprint": fingerprint}
    return candidate, {**fields, "signer": signer, "fingerprint_sha256": sha256(fingerprint.encode("ascii")).hexdigest(),
                       "signed_fields": ["store_path", "nar_hash_nix32", "nar_size", "references"],
                       "references": [], "cache_deriver": CACHE_DERIVER}


def collect(evidence, source_archive):
    parent = evidence.parent
    prior = resolved_reader(parent)
    owner = prior["owner_reader"](parent)
    cache = owner["read_reviewed"](parent / "P0-05-postgres-cached-recipes" / "verify.py", owner["CACHED_TOOL"])
    coord = cache["load_reviewed"](parent / "P0-05-postgres-nix-source-coordinates" / "verify.py", cache["COORD_TOOL"])
    tools = coord["load_reviewed"](parent / "P0-05-postgres-nar-content" / "verify.py", coord["NAR_TOOL"])
    reader = coord["load_reviewed"](parent / "P0-05-postgres-server-source-notice" / "verify.py", coord["DERIVE_TOOL"])
    transport = cache["load_reviewed"](parent / "P0-05-postgres-missing-derivations" / "discover.py", cache["DISCOVERY_TOOL"])
    fetchzip = cache["load_reviewed"](parent / "P0-05-postgres-recovered-recursive-notices" / "verify.py", FETCHZIP_TOOL)
    recursive = cache["load_reviewed"](parent / "P0-05-postgres-recursive-source-notices" / "verify.py", cache["NAR_TOOL"])
    flat = cache["load_reviewed"](parent / "P0-05-postgres-flat-source-notices" / "verify.py", recursive["NOTICE_TOOL"])
    report = tools["locked_json"](parent / "P0-05-postgres-resolved-cache-sources" / "verification.json", COORDINATES)
    owners = owner_scope(report, coord["STORE_PATH"])
    dependencies = prior["authenticated_dependencies"](parent, cache, coord, tools, reader)
    checked_recipe(dependencies[RECIPE], coord, reader, fetchzip)
    probes = tools["locked_json"](evidence / "probes.json", PROBES)
    checked_probes(probes)
    require(source_archive.is_file() and not source_archive.is_symlink()
            and source_archive.stat().st_size == probes["declared_archive"]["body_bytes"], "Invalid declared archive file")
    tree, selected, _ = recursive["replay_tar"](source_archive, probes["declared_archive"], NAR_SHA256,
                                               next(iter(owners.values())), tools, flat)
    require(tree["state"] == "source_tree_verified" and set(selected) == {NOTICE}, "Declared archive or notice differs")
    with gzip.open(evidence / "source.narinfo.gz", "rb") as content:
        raw = content.read(probes["nixos_narinfo"]["body_bytes"] + 1)
    require(len(raw) == probes["nixos_narinfo"]["body_bytes"] and sha256(raw).hexdigest() == probes["nixos_narinfo"]["body_sha256"],
            "Retained cache descriptor bytes differ")
    candidate, descriptor = signed_descriptor(raw, tree["actual_nar"], cache, transport)
    cache["verified_signatures"]({SOURCE: candidate}, parent / "P0-05-postgres-cached-recipes" / "check-signatures.swift")
    notice = selected[NOTICE]
    return {"source_coordinates_sha256": COORDINATES, "request_observations_sha256": PROBES, "source": SOURCE, "owners": owners,
            "image_recipe": RECIPE, "image_recipe_sha256": RECIPE_SHA256, "post_fetch_sha256": POST_FETCH,
            "source_coordinate_status": FIXED_SCOPE["state"], "cache_descriptor_observation": probes["nixos_narinfo"],
            "declared_archive": probes["declared_archive"], "tree": tree, "verified_cache_descriptor": descriptor,
            "notice": {"path": NOTICE, "sha256": sha256(notice).hexdigest(), "bytes": len(notice)}}, notice


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--notice", type=Path, required=True)
    args = parser.parse_args()
    try:
        report, notice = collect(Path(__file__).resolve().parent, args.archive)
        with tempfile.NamedTemporaryFile(dir=args.notice.parent) as staged:
            staged.write(notice)
            staged.flush()
            os.link(staged.name, args.notice)
        print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
    except (OSError, EOFError, TypeError, ValueError, KeyError, SyntaxError, tarfile.TarError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
