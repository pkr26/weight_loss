"""Recompute Nix content hashes in the locked PostgreSQL image."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import gzip
import json
from pathlib import Path
import shutil
import stat
import struct
import tarfile
import tempfile


ARCHIVE_HASH = "0500b43fad8e9ea118e3f4ea00f3ead8f6c43bea97c62ddf8fe706139f2f1484"
MANIFEST = "sha256:2163c5dca3899d27b2020a08844e6c5386d8ea954c5a2259e78cc0c7945bc33c"
CONFIG = "sha256:75ccfdac79f49f35dd22228f76f5c39140bc985afc8c4913cdc0e9858cb27c98"
BINDING = "8bc12dd6bb1f21d0c04dbb3742d04c81148b4a5ee2f912b87cbd968a78acf1c3"
STORE_INDEX = "b48023d27d91b28f8995720940acdb138f71c7f2dee517b76d3d12733f37d9db"
CHUNK = 1024 * 1024
STORE = ("nix", "store")
NIX_LAYER = 4


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read_digest(stream, copy_to=None):
    result = sha256()
    for piece in iter(lambda: stream.read(CHUNK), b""):
        result.update(piece)
        if copy_to is not None:
            copy_to.write(piece)
    return result.hexdigest()


def locked_json(path, digest):
    data = path.read_bytes()
    check(sha256(data).hexdigest() == digest, f"Changed evidence input {path.name}")
    return json.loads(data)


def blob_name(digest):
    return "blobs/" + digest.replace(":", "/")


def open_regular(tar, name):
    member = tar.getmember(name)
    check(member.isfile() and member.sparse is None, "Image archive metadata must be a regular file")
    return tar.extractfile(member)


def read_oci(image):
    with open_regular(image, "manifest.json") as manifest_file:
        saved = json.load(manifest_file)
    with open_regular(image, "oci-layout") as layout_file:
        check(json.load(layout_file).get("imageLayoutVersion") == "1.0.0", "Unexpected OCI export layout")
    with open_regular(image, "index.json") as index_file:
        index = json.load(index_file)
    with open_regular(image, blob_name(MANIFEST)) as manifest_file:
        raw_manifest = manifest_file.read()
    check("sha256:" + sha256(raw_manifest).hexdigest() == MANIFEST, "OCI manifest digest mismatch")
    check(index["schemaVersion"] == 2 and index["mediaType"] == "application/vnd.oci.image.index.v1+json",
          "Unexpected OCI export index")
    selected = [row for row in index["manifests"] if row["digest"] == MANIFEST]
    check(len(selected) == 1 and selected[0]["size"] == len(raw_manifest)
          and selected[0]["mediaType"] == "application/vnd.oci.image.manifest.v1+json"
          and selected[0]["platform"] == {"os": "linux", "architecture": "arm64"},
          "OCI export index does not bind the locked Linux ARM64 manifest")
    manifest = json.loads(raw_manifest)
    check(manifest["config"]["digest"] == CONFIG, "Unpinned OCI configuration")
    with open_regular(image, blob_name(CONFIG)) as config_file:
        config = config_file.read()
    check(len(config) == manifest["config"]["size"] and "sha256:" + sha256(config).hexdigest() == CONFIG,
          "OCI configuration digest or size mismatch")
    platform = json.loads(config)
    check((platform["os"], platform["architecture"]) == ("linux", "arm64"), "Unexpected OCI platform")
    layers = manifest["layers"]
    names = [blob_name(layer["digest"]) for layer in layers]
    check(len(layers) == 29 and len(set(names)) == 29, "Unexpected OCI layer inventory")
    check(len(saved) == 1 and saved[0]["Config"] == blob_name(CONFIG) and saved[0]["Layers"] == names,
          "Docker compatibility manifest disagrees with OCI manifest")
    return layers


def path_parts(name):
    while name.startswith("./"):
        name = name[2:]
    if name in ("", "."):
        return ()
    parts = tuple(name.rstrip("/").split("/"))
    check(not any(part in ("", ".", "..") or "\0" in part for part in parts), "Unsafe tar member name")
    return parts


def store_members(layer):
    entries = {}
    for member in layer:
        path = path_parts(member.name)
        if not path:
            check(member.isdir(), "Archive root is not a directory")
            continue
        parent, name = path[:-1], path[-1]
        if name.startswith(".wh."):
            hidden = parent + (name[4:],)
            opaque_ancestor = name == ".wh..wh..opq" and STORE[:len(parent)] == parent
            check(not (opaque_ancestor or STORE[:len(hidden)] == hidden or parent[:2] == STORE),
                  "Whiteout affects the Nix store")
        elif path in (STORE[:1], STORE):
            check(member.isdir(), "Non-directory replaces a Nix store ancestor")
        elif path[:2] == STORE:
            check(path not in entries, "Duplicate Nix store member")
            check(member.isdir() or member.issym() or (member.isfile() and member.sparse is None),
                  "Unsupported Nix store member type")
            if member.issym():
                check(member.linkname and "\0" not in member.linkname, "Invalid Linux symlink target")
            entries[path] = member
    return entries


def apply_additions(tree, additions):
    changed = []
    for path, member in additions.items():
        if member.isdir():
            check(path in tree and tree[path].isdir(), "Overlay directory differs from the initial tree")
        else:
            check(path not in tree and member.issym(), "Unsupported Nix store overlay change")
            check(path[:-1] in tree and tree[path[:-1]].isdir(), "Overlay link has no initial parent directory")
            tree[path] = member
            changed.append({"path": "/" + "/".join(path), "target": member.linkname})
    return changed


def native_bytes(value):
    return value.encode("utf-8", "surrogateescape")


def child_index(tree):
    children = defaultdict(list)
    for path in tree:
        parent = path[:-1]
        if parent != STORE:
            check(parent in tree and tree[parent].isdir(), "Nix tree has a non-directory or missing parent")
            children[parent].append(path)
    return {parent: sorted(paths, key=lambda path: native_bytes(path[-1])) for parent, paths in children.items()}


def nar_hash(path, tree, children, tar):
    digest = sha256()
    length = 0

    def write(data):
        nonlocal length
        digest.update(data)
        length += len(data)

    def field(value):
        write(struct.pack("<Q", len(value)))
        write(value)
        write(bytes(-len(value) % 8))

    def node(current):
        member = tree[current]
        field(b"(")
        field(b"type")
        if member.isdir():
            field(b"directory")
            for child in children.get(current, ()):
                for value in (b"entry", b"(", b"name", native_bytes(child[-1]), b"node"):
                    field(value)
                node(child)
                field(b")")
        elif member.issym():
            field(b"symlink")
            field(b"target")
            field(native_bytes(member.linkname))
        else:
            field(b"regular")
            if member.mode & stat.S_IXUSR:
                field(b"executable")
                field(b"")
            field(b"contents")
            write(struct.pack("<Q", member.size))
            start = length
            with tar.extractfile(member) as data:
                for piece in iter(lambda: data.read(CHUNK), b""):
                    write(piece)
            check(length - start == member.size, "Incomplete tar member content")
            write(bytes(-member.size % 8))
        field(b")")

    field(b"nix-archive-1")
    node(path)
    return {"hash": "sha256:" + digest.hexdigest(), "size": length}


def compute(archive_path, binding, index):
    with tempfile.TemporaryFile() as raw_archive, tempfile.TemporaryFile() as expanded:
        with archive_path.open("rb") as source:
            check(read_digest(source, raw_archive) == ARCHIVE_HASH, "Unexpected PostgreSQL archive digest")
        raw_archive.seek(0)
        with tarfile.open(fileobj=raw_archive, mode="r:") as archive:
            layers = read_oci(archive)
            changes = []
            for layer_number, layer in enumerate(layers, 1):
                check(layer["mediaType"] == "application/vnd.oci.image.layer.v1.tar+gzip", "Unsupported layer encoding")
                member = archive.getmember(blob_name(layer["digest"]))
                check(member.isfile() and member.sparse is None and member.size == layer["size"],
                      "Unexpected OCI layer container or size")
                with archive.extractfile(member) as packed:
                    check("sha256:" + read_digest(packed) == layer["digest"], "OCI layer digest mismatch")
                    packed.seek(0)
                    if layer_number == NIX_LAYER:
                        with gzip.GzipFile(fileobj=packed) as layer_file:
                            shutil.copyfileobj(layer_file, expanded, CHUNK)
                        expanded.seek(0)
                        with tarfile.open(fileobj=expanded, mode="r:") as layer_file:
                            initial = store_members(layer_file)
                        final = initial.copy()
                    else:
                        with tarfile.open(fileobj=packed, mode="r|gz") as layer_file:
                            additions = store_members(layer_file)
                        if additions:
                            check(layer_number > NIX_LAYER, "Nix store entries precede the initial tree")
                            for change in apply_additions(final, additions):
                                changes.append({"layer": layer_number, "digest": layer["digest"], **change})
            expected = [{"layer": row["layer"], "digest": row["layer_digest"], "path": row["path"],
                         "target": row["target"]} for row in binding["post_copy_store_symlinks"]]
            check(changes == expected, "Final store overlays disagree with the independent index")
        expanded.seek(0)
        with tarfile.open(fileobj=expanded, mode="r:") as store_tar:
            return compare(store_tar, initial, final, changes, index, binding)


def compare(tar, initial, final, changes, index, binding):
    initial_children, final_children = child_index(initial), child_index(final)
    changed_roots = {path_parts(change["path"][1:])[:3] for change in changes}
    records = {}
    counts = Counter()
    for name, row in sorted(index.items()):
        path = path_parts(name[1:])
        check(len(path) == 3 and path[:2] == STORE and path in initial, "Registered path absent from initial store")
        registered = {"hash": row["nar_hash"], "size": row["nar_size"]}
        before = nar_hash(path, initial, initial_children, tar)
        after = nar_hash(path, final, final_children, tar) if path in changed_roots else before
        records[name] = {"registered": registered, "initial": before, "final": after,
                         "active_profile": row["active_profile"], "registered_cache_keys": row["cache_keys"]}
        for label, applicable in (("all", True), ("active", row["active_profile"]), ("with_cache_keys", row["cache_keys"])):
            if applicable:
                counts[f"{label}_paths"] += 1
                counts[f"{label}_initial_matches"] += before == registered
                counts[f"{label}_final_matches"] += after == registered
    check(counts["all_paths"] == binding["counts"]["other_registered_paths"]
          and counts["active_paths"] == binding["counts"]["active_profile_paths"]
          and counts["with_cache_keys_paths"] == binding["counts"]["registered_signed_other_paths"],
          "Registered path, active profile or cache-key count drift")
    return {"archive_sha256": ARCHIVE_HASH, "manifest": MANIFEST, "config": CONFIG,
            "input_sha256": {"binding": BINDING, "store_index": STORE_INDEX}, "verified_layers": 29,
            "excluded_registered_derivations": binding["counts"]["derivation_files"],
            "counts": dict(counts), "store_additions": changes, "paths": records}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    args = parser.parse_args()
    inputs = Path(__file__).resolve().parents[1] / "P0-05-postgres-nix-closure"
    try:
        binding = locked_json(inputs / "binding.json", BINDING)
        index = locked_json(inputs / "store-index.json", STORE_INDEX)
        report = compute(args.archive, binding, index)
        print(json.dumps(report, indent=2))
    except (OSError, ValueError, tarfile.TarError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
