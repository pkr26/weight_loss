"""Verify pinned source notices against Git trees and prior Edge code evidence."""
import configparser
from collections import defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import sys


NOTICE_INVENTORY = {
    "rusty-v8": {"LICENSE"},
    "v8": {"LICENSE", "LICENSE.v8", "LICENSE.fdlibm", "LICENSE.strongtalk"},
    "icu": {"LICENSE"},
    "libcxx": {"LICENSE.TXT"},
    "libcxxabi": {"LICENSE.TXT"},
    "abseil": {"LICENSE"},
}
EDGE_EXECUTABLE_SHA = "43175d385f8ba76be634c0f37857a5744dc92b275b4b3c9f45abbbee8cef97b9"
RUSTY_V8_REPOSITORY = "https://github.com/supabase/rusty_v8.git"
SOURCE_MANIFEST_SHA = "e41d924c77e18a2320c775e5c46acd019f3e24b83ede831d8bf986673ab28661"
GITILES_PREFIX = ")]}'\n"


def require(condition, description):
    if not condition:
        raise ValueError(description)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def git_hash(kind, data):
    header = f"{kind} {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data, usedforsecurity=False).hexdigest()


def read_checked(path, expected):
    with gzip.open(path, "rb") as stream:
        data = stream.read()
    require(sha256(data) == expected, f"Digest mismatch for {path.name}")
    return json.loads(data)


def provider_json(raw, provider):
    if provider == "gitiles":
        require(raw.startswith(GITILES_PREFIX), "Expected the Gitiles JSON prefix")
        raw = raw[len(GITILES_PREFIX):]
    return json.loads(raw)


def tree_hash(entries):
    framed = []
    for name, mode, oid in entries:
        encoded = name.encode("utf-8")
        require(bool(encoded) and b"/" not in encoded and b"\0" not in encoded,
                "Invalid Git tree entry name")
        require(mode in {0o40000, 0o100644, 0o100755, 0o120000, 0o160000},
                "Unsupported Git tree entry mode")
        object_id = bytes.fromhex(oid)
        require(len(object_id) == 20, "Invalid Git tree object id")
        sort_key = encoded + (b"/" if mode == 0o40000 else b"")
        framed.append((sort_key, f"{mode:o} ".encode("ascii") + encoded + b"\0" + object_id))
    return git_hash("tree", b"".join(raw for _, raw in sorted(framed)))


def verify_provider_tree(key, source, record):
    provider = source["provider"]
    require(provider in {"github", "gitiles"}, f"Unrecognized source provider for {key}")
    commit = provider_json(record["commit"], provider)
    tree = provider_json(record["tree"], provider)
    if provider == "github":
        require(commit["sha"] == source["revision"] and commit["tree"]["sha"] == source["tree"]
                and tree["sha"] == source["tree"] and tree["truncated"] is False,
                f"GitHub commit or tree identity mismatch for {key}")
        rows = [(item["path"], int(item["mode"], 8), item["sha"]) for item in tree["tree"]]
    else:
        require(commit["commit"] == source["revision"] and commit["tree"] == source["tree"]
                and tree["id"] == source["tree"], f"Gitiles commit or tree identity mismatch for {key}")
        rows = [(item["name"], item["mode"], item["id"]) for item in tree["entries"]]

    index = {}
    directory_ids = {"": source["tree"]}
    children = defaultdict(list)
    for path, mode, oid in rows:
        require(path and path not in index, f"Duplicate or empty source path in {key}")
        directory, _, name = path.rpartition("/")
        children[directory].append((name, mode, oid))
        index[path] = (mode, oid)
        if mode == 0o40000:
            directory_ids[path] = oid
    require(children.keys() <= directory_ids.keys(), f"Missing parent directory in {key}")
    for directory, entries in children.items():
        require(tree_hash(entries) == directory_ids[directory], f"Tree content mismatch in {key}/{directory}")
    require("" in children, f"No source root entries in {key}")
    return index, len(children)


def verify_notices(area, key, source, source_index):
    require(source["notices"].keys() == NOTICE_INVENTORY[key], f"Incomplete notice inventory for {key}")
    result = {}
    for filename, expected in source["notices"].items():
        path = area / "notices" / key / (filename + ".gz")
        with gzip.open(path, "rb") as stream:
            data = stream.read(expected["bytes"] + 1)
        require(len(data) == expected["bytes"] and sha256(data) == expected["sha256"],
                f"Notice byte mismatch for {key}/{filename}")
        blob = git_hash("blob", data)
        require(blob == expected["git_blob_sha1"] and source_index[filename] == (0o100644, blob),
                f"Notice Git blob mismatch for {key}/{filename}")
        result[filename] = expected
    return result


def bind_witness(source, rust, native):
    witness = source["code_witness"]
    if witness["kind"] == "rust":
        rows = [row for row in rust["attribution"]["witnesses"] if row["category"] == "git_revision"
                and row["identity"] == witness["identity"]
                and row["identity_details"]["revision"] == source["revision"]]
        require(len(rows) == 1, "Expected the exact Rusty V8 Git code witness")
        return {"kind": "rust", **rows[0]["witness"]}
    require(witness["kind"] == "native", "Unsupported source witness kind")
    rows = [row for row in native["exact_matches"] if row["symbol"] == witness["symbol"]
            and row["member"]["name"] == witness["member"] and row["result"] == "exact_bytes"]
    require(len(rows) == 1, f"Expected one native witness for {witness['symbol']}")
    row = rows[0]
    return {"kind": "native", "member": witness["member"], "symbol": row["symbol"],
            "linked_address": row["linked_address"], "linked_file_offset": row["linked_file_offset"],
            "code_sha256": row["code_sha256"]}


def verify(area):
    manifest_bytes = (area / "sources.json").read_bytes()
    require(sha256(manifest_bytes) == SOURCE_MANIFEST_SHA, "Source manifest differs from the approved input")
    manifest = json.loads(manifest_bytes)
    sources = manifest["sources"]
    metadata = read_checked(area / "provider-records.json.gz", manifest["provider_records_sha256"])
    require(sources.keys() == metadata.keys() == NOTICE_INVENTORY.keys(), "Source inventory differs")
    wrapper = sources["rusty-v8"]
    require(wrapper["repository"] == RUSTY_V8_REPOSITORY and wrapper["provider"] == "github",
            "Expected the pinned Rusty V8 source repository")
    evidence = area.parent
    rust = read_checked(evidence / "P0-05-edge-rust-linkage/witnesses.json.gz", manifest["rust_report_sha256"])
    native = read_checked(evidence / "P0-05-edge-v8-archive/matches.json.gz", manifest["native_report_sha256"])
    require(rust["elf"]["executable_sha256"] == native["executable_sha256"] == EDGE_EXECUTABLE_SHA,
            "Prior code evidence must describe the same locked Edge executable")
    root_index, root_trees = verify_provider_tree("rusty-v8", wrapper, metadata["rusty-v8"])
    gitmodules = (area / "rusty-v8.gitmodules").read_bytes()
    require(sha256(gitmodules) == manifest["gitmodules_sha256"]
            and root_index[".gitmodules"] == (0o100644, git_hash("blob", gitmodules)),
            "Rusty V8 gitmodules do not match the pinned tree")
    submodules = configparser.ConfigParser(interpolation=None)
    submodules.read_string(gitmodules.decode("utf-8"))

    results = {}
    for key, source in sources.items():
        gitlink = source["rusty_v8_gitlink"]
        expected_kind = "rust" if key == "rusty-v8" else "native"
        require(source["code_witness"]["kind"] == expected_kind, f"Incorrect witness kind for {key}")
        if key == "rusty-v8":
            require(gitlink is None, "Rusty V8 is the parent source repository")
            index, trees = root_index, root_trees
        else:
            entry = submodules[f'submodule "{gitlink}"']
            require(root_index[gitlink] == (0o160000, source["revision"])
                    and entry["path"] == gitlink and entry["url"] == source["repository"],
                    f"Rusty V8 pinned source gitlink mismatch for {key}")
            index, trees = verify_provider_tree(key, source, metadata[key])
        results[key] = {
            "repository": source["repository"], "provider": source["provider"],
            "revision": source["revision"], "tree": source["tree"], "trees_checked": trees,
            "code_witness": bind_witness(source, rust, native),
            "notices": verify_notices(area, key, source, index),
        }
    return {"executable_sha256": EDGE_EXECUTABLE_SHA, "source_manifest_sha256": SOURCE_MANIFEST_SHA, "sources": results,
            "image_notice_delivery_verified": False, "complete_attribution": False,
            "publisher_signature_verified": False}


if __name__ == "__main__":
    try:
        result = verify(Path(__file__).resolve().parent)
    except (KeyError, OSError, ValueError, EOFError, configparser.Error) as error:
        sys.exit(str(error))
    print(json.dumps(result, indent=2))
