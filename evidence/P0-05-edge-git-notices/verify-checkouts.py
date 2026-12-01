"""Verify source notices for the remaining witnessed Edge Cargo Git checkouts."""
import base64
import gzip
import hashlib
import json
from pathlib import Path
import re
import runpy
import sys
from urllib.parse import urlsplit

import tomli


WITNESS_SHA = "417dc3b3fb3555f04b6ed799091ddcdeb42a4cae14312511fe8a54160492c7a7"
LOCK_SHA = "e64891d7b2aa7bba1f5356a03e6a23ec3766858b770ad365d67d363fb8bd9d0c"
CHECKOUTS_SHA = "d0927ad7f63cddcb61f3b9a19ab83fcff461c3050d5a2fcc9bf2583b384b071b"
ROOT_NOTICES = {"supabase/eszip": "LICENSE", "supabase/deno_core": "LICENSE.md"}


def require(condition, description):
    if not condition:
        raise ValueError(description)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def read_pinned(path, expected):
    data = gzip.decompress(path.read_bytes())
    require(sha256(data) == expected, f"Digest mismatch for {path.name}")
    return data


def checkout_key(witness):
    details = witness["identity_details"]
    origin = urlsplit(details["source"].removeprefix("git+"))
    require(origin.scheme == "https" and origin.netloc == "github.com", "Unexpected Cargo Git origin")
    project = origin.path.strip("/").removesuffix(".git")
    return f"github/{project}/{details['revision']}"


def reconstruct_candidates(accepted, witnessed, locked, project):
    workspace = tomli.loads(accepted["Cargo.toml"].decode()).get("workspace", {}).get("package", {})
    candidates = {}
    for path, raw in sorted(accepted.items()):
        if not (path == "Cargo.toml" or path.endswith("/Cargo.toml")):
            continue
        package = tomli.loads(raw.decode()).get("package")
        if not package:
            continue
        name = package["name"]
        version = package.get("version")
        license_expression = package.get("license")
        if version == {"workspace": True}:
            version = workspace.get("version")
        if license_expression == {"workspace": True}:
            license_expression = workspace.get("license")
        require(name not in candidates and license_expression == "MIT" and not package.get("license-file"),
                f"Unexpected source manifest license or duplicate in {project}/{path}")
        candidates[name] = {"manifest": path, "version": version, "license_expression": license_expression}
    discovered = {(name, metadata["version"]) for name, metadata in candidates.items()}
    require(discovered == witnessed == locked, f"Cargo candidate scopes differ for {project}")
    return candidates


def witnessed_source(witness, ref, accepted):
    repository = witness["identity_details"]["repository"]
    selected = witness["witness"]
    match = re.fullmatch(rf"/usr/local/cargo/git/checkouts/{re.escape(repository)}-[a-f0-9]{{16}}/([a-f0-9]{{7,40}})/(.+)",
                         selected["file"])
    require(match and ref.startswith(match[1]), "Witness source path differs from the pinned checkout")
    relative = match[2]
    lines = accepted[relative].splitlines(keepends=True)
    line = selected["line"]
    require(1 <= line <= len(lines), "Witness source line is outside the pinned file")
    return {"path": relative, "line": line, "file_sha256": sha256(accepted[relative]),
            "line_sha256": sha256(lines[line - 1]), "address": selected["address"],
            "end_address": selected["end_address"]}


def verify(area):
    prior = area.parent / "P0-05-edge-rust-linkage"
    witnesses = json.loads(read_pinned(prior / "witnesses.json.gz", WITNESS_SHA))
    lock = tomli.loads(read_pinned(prior / "Cargo.lock.gz", LOCK_SHA).decode())
    packet = json.loads(read_pinned(area / "source-checkouts.json.gz", CHECKOUTS_SHA))
    blobs = {checksum: base64.b64decode(value, validate=True) for checksum, value in packet["blobs_base64"].items()}
    require(all(sha256(data) == checksum for checksum, data in blobs.items()), "Source blob checksum differs")
    git_tools = runpy.run_path(area.parent / "P0-05-edge-v8-notices/verify-notices.py")
    registry = runpy.run_path(area.parent / "P0-05-edge-registry-notices/crate-notices.py")
    upstream = runpy.run_path(area.parent / "P0-05-edge-registry-upstream-notices/verify-upstream.py")
    targets = {}
    for witness in witnesses["attribution"]["witnesses"]:
        if witness["category"] != "git_revision":
            continue
        key = checkout_key(witness)
        if key.startswith("github/supabase/rusty_v8/"):
            continue
        targets[key] = witness
    groups = packet["groups"]
    require(targets.keys() == groups.keys() and {group["project"] for group in groups.values()} == ROOT_NOTICES.keys(),
            "Remaining Cargo Git witness inventory differs")

    results = {}
    for key, group in groups.items():
        project = group["project"]
        witness = targets[key]
        require(group["commit"]["method"] == "git_object", f"Expected a raw Git commit for {project}")
        trees, accepted = upstream["verify_group"](key, group, blobs, git_tools["git_hash"], git_tools["tree_hash"])
        named = []
        for parent, entries in trees.items():
            for name, (mode, _) in entries.items():
                relative = f"{parent}/{name}" if parent else name
                if mode == 0o40000:
                    require(relative in trees, f"Missing Git tree {project}/{relative}")
                if mode in {0o100644, 0o100755} and registry["is_named_notice"](relative):
                    named.append(relative)
        require(named == [ROOT_NOTICES[project]] and named[0] in accepted, f"Source notice inventory differs for {project}")
        source = witnessed_source(witness, group["revision"], accepted)
        witnessed = {(row["name"], row["version"]) for row in witness["identity_details"]["lock_candidates"]}
        locked = {(row["name"], row["version"]) for row in lock["package"] if row.get("source") == witness["identity"]}
        results[project] = {
            "revision": group["revision"], "root_tree": group["root_tree"], "trees_checked": len(trees),
            "repository_code_witness": source,
            "locked_source_manifest_candidates": reconstruct_candidates(accepted, witnessed, locked, project),
            "notice_path": named[0], "notice_sha256": sha256(accepted[named[0]]),
        }
    return {"executable_sha256": witnesses["elf"]["executable_sha256"], "cargo_lock_sha256": LOCK_SHA,
            "witness_report_sha256": WITNESS_SHA, "checkout_packet_sha256": CHECKOUTS_SHA,
            "repositories": results, "per_package_linkage_verified": False,
            "image_notice_delivery_verified": False, "publisher_signature_verified": False}


if __name__ == "__main__":
    try:
        require(tomli.__version__ == "2.2.1", "Expected Tomli 2.2.1")
        report = verify(Path(__file__).resolve().parent)
    except (KeyError, OSError, ValueError, EOFError) as error:
        sys.exit(str(error))
    print(json.dumps(report, indent=2))
