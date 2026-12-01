"""Verify upstream notice observations for the Edge registry archive gaps."""
import argparse
import base64
import gzip
import hashlib
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
import runpy
import tarfile
from urllib.parse import quote, urlsplit

import tomli


REGISTRY_REPORT_SHA = "312ee361e392d26abd94d9276fd7487a34db4baa7cc6d857893a0334895cc1d4"
SOURCE_PACKET_SHA = "5dbb38fd185cc9139aa580cb3dab597eec89a530d1cec1db51475290c9f11ff5"
FILE_MODES = {0o100644, 0o100755}
TREE_MODE = 0o40000
SOURCE_CANDIDATES = {
    "fqdn-0.3.11": ("Orange-OpenSource/fqdn", "8eb5312f579ef2828aa1311053bfe9c492c6e6c6", "archive_content"),
    "fxhash-0.2.1": ("cbreeden/fxhash", "537570af68de22d2f4bbdd5bee5d6e07268e6f42", "archive_content"),
    "aead-gcm-stream-0.4.0": (
        "littledivy/aead-gcm-stream", "2737345ddbccd5b3e1ae41060b136cfc3e0cb610",
        "archive_content_and_packaged_revision",
    ),
}
INLINE_HINT = re.compile(br"copyright|spdx-license-identifier|licensed under", re.IGNORECASE)


def require(condition, description):
    if not condition:
        raise ValueError(description)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def read_pinned(path, expected):
    data = gzip.decompress(path.read_bytes())
    require(sha256(data) == expected, f"Digest mismatch for {path.name}")
    return json.loads(data)


def source_identity(identity, package):
    vcs = (package["packaged_vcs_info"] or {}).get("publisher_fields") or {}
    if identity in SOURCE_CANDIDATES:
        project, revision, method = SOURCE_CANDIDATES[identity]
        if method == "archive_content_and_packaged_revision":
            require(vcs["git"]["sha1"] == revision, f"Packaged revision differs for {identity}")
        return "github", project, revision, method
    origin = urlsplit(package["repository"])
    require(origin.scheme == "https" and origin.netloc in {"github.com", "gitlab.redox-os.org"},
            f"Unsupported upstream origin for {identity}")
    parts = origin.path.strip("/").split("/")
    require(len(parts) >= 2, f"Expected an owner and project for {identity}")
    project = f"{parts[0]}/{parts[1].removesuffix('.git')}"
    provider = "github" if origin.netloc == "github.com" else "gitlab-redox"
    return provider, project, vcs["git"]["sha1"], "packaged_vcs"


def verify_group(key, group, blobs, git_hash, tree_hash):
    require(key == "/".join(group[field] for field in ("provider", "project", "revision")),
            f"Group source identity differs for {key}")
    root_id = group["root_tree"]
    proofs = group["tree_proofs"]
    observations = group["file_observations"]
    if root_id is None:
        require(not proofs and not observations and "commit" not in group,
                f"Unavailable source contains accepted files for {key}")
        return {}, {}

    commit = group["commit"]
    raw = blobs[commit["sha256"]]
    if commit["method"] == "git_object":
        require(git_hash("commit", raw) == group["revision"]
                and raw.split(b"\n", 1)[0] == f"tree {root_id}".encode(),
                f"Commit object differs for {key}")
    else:
        require(commit["method"] == "github_api" and group["provider"] == "github",
                f"Unsupported commit receipt for {key}")
        record = json.loads(raw)
        require(record["sha"] == group["revision"] and record["tree"]["sha"] == root_id,
                f"Publisher commit or tree differs for {key}")

    require(proofs[""]["tree"] == root_id, f"Root tree differs for {key}")
    trees = {}
    for path, proof in proofs.items():
        rows = proof["entries"]
        index = {name: (mode, oid) for name, mode, oid in rows}
        require(len(rows) == len(index) and tree_hash(rows) == proof["tree"], f"Tree content differs in {key}/{path}")
        trees[path] = index
    for path, proof in proofs.items():
        if path:
            parent, _, name = path.rpartition("/")
            require(trees[parent][name] == (TREE_MODE, proof["tree"]), f"Tree parent differs in {key}/{path}")

    accepted = {}
    host = (f"https://raw.githubusercontent.com/{group['project']}/{group['revision']}"
            if group["provider"] == "github"
            else f"https://gitlab.redox-os.org/{group['project']}/-/raw/{group['revision']}")
    for path, observation in observations.items():
        parent, _, name = path.rpartition("/")
        mode, oid = trees[parent][name]
        require(mode in FILE_MODES and oid == observation["git_blob"]
                and observation["url"] == f"{host}/{quote(path, safe='/')}", f"Blob source differs in {key}/{path}")
        if observation.get("blob_verified"):
            data = blobs[observation["sha256"]]
            require(observation["http_status"] == 200 and len(data) == observation["bytes"]
                    and git_hash("blob", data) == oid, f"Blob bytes differ in {key}/{path}")
            accepted[path] = data
    return trees, accepted


def read_package(cache, package, collector):
    identity = collector["Package"](package["name"], package["version"], package["archive_sha256"])
    encoded = collector["load_archive"](cache / identity.archive_name, identity.checksum)
    with tarfile.open(fileobj=BytesIO(encoded), mode="r:gz") as archive:
        return {path: collector["read_member"](archive, entry)
                for path, entry in collector["crate_members"](archive, identity).items() if entry.isfile()}


def compare_archive_content(archived, trees, git_hash):
    original = archived.copy()
    original.pop(".cargo_vcs_info.json", None)
    if "Cargo.toml.orig" in original:
        original["Cargo.toml"] = original.pop("Cargo.toml.orig")
    tracked = {}
    for directory, entries in trees.items():
        for name, (mode, oid) in entries.items():
            path = f"{directory}/{name}" if directory else name
            if mode == TREE_MODE:
                require(path in trees, f"Archive comparison lacks source tree {path}")
            elif mode in FILE_MODES:
                tracked[path] = oid
    common = sorted(original.keys() & tracked.keys())
    matched = [path for path in common if git_hash("blob", original[path]) == tracked[path]]
    require(len(matched) == len(common) and any(path.endswith(".rs") for path in matched),
            "Archived source comparison has changed or missing corresponding Rust code")
    return {"matched": matched, "archive_only": sorted(original.keys() - tracked.keys()),
            "tree_only": sorted(tracked.keys() - original.keys())}


def inline_hints(archived):
    result = []
    for path, data in sorted(archived.items()):
        name = PurePosixPath(path).name.casefold()
        if not (name.endswith(".rs") or name.startswith("readme")):
            continue
        lines = data.splitlines(keepends=True)[:32]
        matches = [index for index, line in enumerate(lines, start=1) if INLINE_HINT.search(line)]
        if matches:
            result.append({"path": path, "marker_lines": matches, "prefix_sha256": sha256(b"".join(lines))})
    return result


def verify_package(identity, package, row, group, trees, accepted, archived, collector, git_hash):
    provider, project, revision, method = source_identity(identity, package)
    vcs = (package["packaged_vcs_info"] or {}).get("publisher_fields") or {}
    publisher_path = vcs.get("path_in_vcs")
    require(row["group"] == "/".join((provider, project, revision)) and row["method"] == method
            and row["publisher_repository"] == package["repository"]
            and row["publisher_path"] == publisher_path
            and row["cargo_archive_sha256"] == package["archive_sha256"]
            and row["published_license_expression"] == package["license_expression"],
            f"Source observation is detached from the archived package {identity}")
    report = {
        "group": row["group"], "provenance": method, "published_license_expression": package["license_expression"],
        "publisher_path": publisher_path, "inline_hints": inline_hints(archived),
    }
    if method != "packaged_vcs":
        report["archive_content_comparison"] = compare_archive_content(archived, trees, git_hash)
    if not trees:
        require(row["disposition"] == "source_tree_unavailable" and not row["notice_paths"],
                f"Unavailable source was counted for {identity}")
        report.update(disposition=row["disposition"], notice_candidates=[], unavailable_notice_bytes=[],
                      searched_tree_paths=[], unproven_tree_paths=[], source_manifest_verified=False)
        return report

    manifest_path = row.get("manifest_path")
    searched = row["searched_tree_paths"]
    directory = manifest_path.rpartition("/")[0] if manifest_path else publisher_path or ""
    parts = PurePosixPath(directory).parts
    ancestors = ["/".join(parts[:index]) for index in range(len(parts) + 1)]
    require(searched == [path for path in ancestors if path in trees]
            and row["unproven_tree_paths"] == [path for path in ancestors if path not in trees],
            f"Incomplete source search accounting for {identity}")
    if manifest_path:
        if publisher_path is not None:
            expected_manifest = f"{publisher_path}/Cargo.toml" if publisher_path else "Cargo.toml"
            require(manifest_path == expected_manifest, f"Source manifest leaves the published path for {identity}")
        source = tomli.loads(accepted[manifest_path].decode())["package"]
        require(source["name"] == package["name"] == row["source_name"]
                and source.get("version") == row["source_version"] and source.get("license") == row["source_license"],
                f"Source manifest differs for {identity}")
        version = source.get("version")
        license_expression = source.get("license")
        workspace_path = row.get("workspace_manifest_path")
        if workspace_path:
            allowed_workspaces = {f"{path}/Cargo.toml" if path else "Cargo.toml" for path in searched}
            require(workspace_path in allowed_workspaces, f"Workspace manifest leaves the checked ancestors for {identity}")
            defaults = tomli.loads(accepted[workspace_path].decode())["workspace"]["package"]
            if version == {"workspace": True}:
                version = defaults.get("version")
                require(version == row.get("workspace_version"), f"Workspace version differs for {identity}")
            if license_expression == {"workspace": True}:
                license_expression = defaults.get("license")
                require(license_expression == row.get("workspace_license"), f"Workspace license differs for {identity}")
        report.update(source_manifest=manifest_path, source_version=version, source_license_expression=license_expression,
                      source_version_matches=version == package["version"],
                      source_license_matches=license_expression == package["license_expression"])

    candidates = []
    unavailable = []
    for directory in searched:
        for name, (mode, _) in trees[directory].items():
            path = f"{directory}/{name}" if directory else name
            if mode in FILE_MODES and collector["is_named_notice"](path):
                require(path in group["file_observations"], f"Unrecorded notice lookup for {identity}/{path}")
                if path in accepted:
                    candidates.append({"path": path, "sha256": sha256(accepted[path])})
                else:
                    observation = group["file_observations"][path]
                    unavailable.append({"path": path, "http_status": observation["http_status"],
                                        "git_blob": observation["git_blob"]})
    expected_paths = sorted(item["path"] for item in candidates)
    if candidates:
        disposition = "notice_candidates"
    elif unavailable:
        disposition = "candidate_bytes_unavailable"
    else:
        disposition = "no_candidate_in_checked_trees"
    require(expected_paths == row["notice_paths"] and disposition == row["disposition"],
            f"Notice candidate accounting differs for {identity}")
    report.update(disposition=disposition, source_manifest_verified=bool(manifest_path),
                  notice_candidates=sorted(candidates, key=lambda item: item["path"]),
                  unavailable_notice_bytes=sorted(unavailable, key=lambda item: item["path"]),
                  searched_tree_paths=searched, unproven_tree_paths=row["unproven_tree_paths"])
    return report


def verify(area, cache):
    evidence = area.parent
    collector = runpy.run_path(evidence / "P0-05-edge-registry-notices/crate-notices.py")
    git_tools = runpy.run_path(evidence / "P0-05-edge-v8-notices/verify-notices.py")
    git_hash, tree_hash = git_tools["git_hash"], git_tools["tree_hash"]
    registry = read_pinned(evidence / "P0-05-edge-registry-notices/registry-notices.json.gz", REGISTRY_REPORT_SHA)
    packet = read_pinned(area / "source-packet.json.gz", SOURCE_PACKET_SHA)
    require(packet["registry_report_sha256"] == REGISTRY_REPORT_SHA
            and set(packet["packages"]) == set(registry["no_notice_candidate_bytes"])
            and len(packet["packages"]) == 56, "Registry gap inventory differs")
    blobs = {checksum: base64.b64decode(raw, validate=True) for checksum, raw in packet["blobs_base64"].items()}
    require(all(sha256(data) == checksum for checksum, data in blobs.items()), "Source packet blob checksum differs")
    checked = {key: verify_group(key, group, blobs, git_hash, tree_hash) for key, group in packet["groups"].items()}
    results = {}
    for identity, row in sorted(packet["packages"].items()):
        package = registry["packages"][identity]
        group = packet["groups"][row["group"]]
        trees, names = checked[row["group"]]
        archived = read_package(cache, package, collector)
        results[identity] = verify_package(identity, package, row, group, trees, names, archived, collector, git_hash)
    return {"registry_report_sha256": REGISTRY_REPORT_SHA, "source_packet_sha256": SOURCE_PACKET_SHA,
            "checked_source_groups": len(checked), "packages": results,
            "complete_attribution": False, "image_notice_delivery_verified": False,
            "publisher_signature_verified": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--crate-cache", type=Path, required=True)
    arguments = parser.parse_args()
    try:
        require(tomli.__version__ == "2.2.1", "Expected Tomli 2.2.1")
        report = verify(Path(__file__).resolve().parent, arguments.crate_cache)
    except (KeyError, OSError, ValueError, EOFError, tarfile.TarError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2))
