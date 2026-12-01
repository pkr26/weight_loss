"""Verify published source matching for Edge's two Rust dependency path roots."""
import argparse
import base64
import hashlib
from io import BytesIO
import json
from pathlib import Path
import runpy
import tarfile

import tomli


INDEX_SHA = "5f0bef0799614dd9d4479fc5444abb9a78bfcae49e73e28995f97517780fee92"
BUILDER_SHA = "9c72859ac1877886822bcfa98ca6e1d464c7297cc583e5ed7021f8b3ef4691e0"
BUILDER_BLOB = "ff0d1f3a725d2bfd37c3f3572a136ef7997f55dd"
LIBRARY_LOCK_SHA = "de6cdc3b08816eeed333936c31b81bc19be043596a75042afff6b5c81e35f210"
VENDOR_ROOT = "/rust/deps/"
ALTERNATE_ROOT = "/cargo/registry/src/index.crates.io-6f17d22bba15001f/"


def require(condition, description):
    if not condition:
        raise ValueError(description)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def indexed_packages(area, collector):
    raw = collector["read_pinned_gzip"](area / "registry-index-records.json.gz", INDEX_SHA)
    packages = {}
    for identity, observation in json.loads(raw).items():
        record = json.loads(observation["index_record"])
        name, version, digest = (record[field] for field in ("name", "vers", "cksum"))
        package = collector["Package"](name, version, digest)
        require(identity == package.identity and collector["PACKAGE_NAME"].fullmatch(name)
                and collector["PACKAGE_VERSION"].fullmatch(version) and collector["SHA256"].fullmatch(digest)
                and observation["sparse_url"] == f"https://index.crates.io/{name[:2]}/{name[2:4]}/{name}",
                f"Sparse index identity differs for {identity}")
        packages[identity] = package
    require(len(packages) == 9, "Unexpected sparse registry inventory")
    return packages


def source_locks(prior, toolchain, archive_path, collector, upstream, git_tools):
    root_trees = toolchain["git_trees"](prior / "P0-05-edge-rust-toolchain-notices", upstream, git_tools)
    archive_sha = toolchain["ARCHIVE_SHA"]
    encoded = collector["load_archive"](archive_path, archive_sha)
    with tarfile.open(fileobj=BytesIO(encoded), mode="r:xz") as archive:
        names = collector["crate_members"](archive, collector["Package"]("rust-src", "1.82.0", archive_sha))
        raw = collector["read_member"](archive, names[toolchain["SRC_PREFIX"] + "library/Cargo.lock"])
    require(sha256(raw) == LIBRARY_LOCK_SHA and root_trees["rust"]["library"]["Cargo.lock"]
            == (0o100644, git_tools["git_hash"]("blob", raw)), "Rust library lock does not match the release and Git tree")
    edge_raw = collector["read_pinned_gzip"](prior / "P0-05-edge-rust-linkage/Cargo.lock.gz", collector["LOCK_SHA"])

    def checksums(data):
        return {(item["name"], item["version"]): item["checksum"] for item in tomli.loads(data.decode())["package"]
                if item.get("source") == collector["REGISTRY"]}

    return checksums(raw), checksums(edge_raw)


def compare_paths(witnesses, packages, archived, std_lock):
    text = witnesses["elf"]
    vendor, alternate = {}, {}
    for path, row in witnesses["attribution"]["unattributed_source_files"].items():
        if path.startswith(VENDOR_ROOT):
            result, relative = vendor, path.removeprefix(VENDOR_ROOT)
        elif path.startswith(ALTERNATE_ROOT):
            result, relative = alternate, path.removeprefix(ALTERNATE_ROOT)
        else:
            continue
        identity, _, source_path = relative.partition("/")
        package = packages[identity]
        if result is vendor:
            require(std_lock.get((package.name, package.version)) == package.checksum,
                    f"Rust remapped path has no matching checksum in the library lock for {identity}")
        witness = row["witness"]
        require(witness["file"] == path and text["text_start"] <= witness["address"] < witness["end_address"] <= text["text_end"],
                f"Selected Rust path is outside the executable witness scope for {path}")
        item = {"identity": identity, "archive_path": source_path,
                "address": witness["address"], "end_address": witness["end_address"],
                "line": witness["line"], "witness_intervals": row["intervals"]}
        raw = archived[identity].get(source_path)
        if raw is None:
            item["status"] = "path_absent_from_registry_archive"
        else:
            lines = raw.splitlines(keepends=True)
            if not 1 <= witness["line"] <= len(lines):
                item["status"] = "line_absent_from_registry_source"
            else:
                item.update(status="matching_published_path_and_line", source_sha256=sha256(raw),
                            source_line_sha256=sha256(lines[witness["line"] - 1]))
        result[path] = item
    require(len(vendor) == 54 and len(alternate) == 7
            and {item["identity"] for item in (*vendor.values(), *alternate.values())} == packages.keys(),
            "Selected Rust code witness inventory differs")
    return vendor, alternate


def source_block(lines, first, last, identity):
    starts = [index for index, line in enumerate(lines) if line.strip() == first]
    ends = [index for index, line in enumerate(lines) if line.strip() == last]
    require(len(starts) == len(ends) == 1 and starts[0] < ends[0],
            f"Expected a single external compiler runtime source block for {identity}")
    start, end = starts[0], ends[0]
    return [start + 1, end + 1], b"".join(lines[start:end + 1])


def compiler_source_configuration(raw, identity):
    lines = raw.splitlines(keepends=True)
    line_range, excerpt = source_block(lines, b'let root = match env::var_os("RUST_COMPILER_RT_ROOT") {',
                                       b'let src_dir = root.join("lib/builtins");', identity)
    gate_range, gate = source_block(lines, b'if !cfg!(feature = "mangled-names") && cfg!(feature = "c") {',
                                    b"c::compile(&llvm_target, &target);", identity)
    require(b"-ffile-prefix-map" in excerpt, f"Compiler runtime source remap is absent for {identity}")
    return {"build_rs_sha256": sha256(raw), "configured_external_source": "RUST_COMPILER_RT_ROOT",
            "source_line_range": line_range, "source_block_sha256": sha256(excerpt),
            "source_block_base64": base64.b64encode(excerpt).decode("ascii"),
            "compiler_call_line_range": gate_range, "compiler_call_sha256": sha256(gate),
            "compiler_call_base64": base64.b64encode(gate).decode("ascii")}


def verify(area, cache, archive_path, fetch=False):
    prior = area.parent
    collector = runpy.run_path(prior / "P0-05-edge-registry-notices/crate-notices.py")
    upstream = runpy.run_path(prior / "P0-05-edge-registry-upstream-notices/verify-upstream.py")
    git_tools = runpy.run_path(prior / "P0-05-edge-v8-notices/verify-notices.py")
    toolchain = runpy.run_path(prior / "P0-05-edge-rust-toolchain-notices/verify-rust-source.py")
    std_lock, edge_lock = source_locks(prior, toolchain, archive_path, collector, upstream, git_tools)
    builder = collector["read_pinned_gzip"](area / "rust-builder.rs.gz", BUILDER_SHA)
    remap = b"\n".join(builder.splitlines()[1898:1915])
    require(git_tools["git_hash"]("blob", builder) == BUILDER_BLOB and remap.count(b"=/rust/deps") == 2
            and b"self.config.vendor" in remap and b"RUSTC_CARGO_REGISTRY_SRC_TO_REMAP" in remap,
            "Rust bootstrap remap source differs")
    packages = indexed_packages(area, collector)
    if fetch:
        collector["fetch"](cache, sorted(packages.values()))
    package_rows, archived, notices = {}, {}, {}
    for key, package in packages.items():
        row, blobs = collector["inspect_archive"](cache, package)
        identity = package.name, package.version
        row["rust_library_lock_checksum_matches"] = std_lock.get(identity) == package.checksum
        row["edge_lock_checksum_matches"] = edge_lock.get(identity) == package.checksum
        package_rows[key] = row
        archived[key] = upstream["read_package"](cache, row, collector)
        notices.update(blobs)
    witness_sha = collector["WITNESS_SHA"]
    witnesses = json.loads(collector["read_pinned_gzip"](prior / "P0-05-edge-rust-linkage/witnesses.json.gz", witness_sha))
    vendor, alternate = compare_paths(witnesses, packages, archived, std_lock)
    compiler_inputs = {key: compiler_source_configuration(archived[key]["build.rs"], key)
                       for key in sorted({row["identity"] for row in alternate.values()})}
    return {"executable_sha256": witnesses["elf"]["executable_sha256"], "witness_report_sha256": witness_sha,
            "rust_library_lock_sha256": LIBRARY_LOCK_SHA, "registry_index_packet_sha256": INDEX_SHA,
            "bootstrap_remap_git_blob": BUILDER_BLOB, "bootstrap_remap_lines": [1899, 1915],
            "packages": package_rows, "rust_remapped_paths": vendor, "alternate_cargo_paths": alternate,
            "alternate_compiler_source_configuration": compiler_inputs,
            "notice_blobs_base64": {key: base64.b64encode(notices[key]).decode() for key in sorted(notices)},
            "alternate_compiler_root_verified": False, "complete_toolchain_attribution": False,
            "image_notice_delivery_verified": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--crate-cache", type=Path, required=True)
    parser.add_argument("--rust-source", type=Path, required=True)
    parser.add_argument("--fetch", action="store_true", help="Populate a missing source archive cache")
    args = parser.parse_args()
    try:
        require(tomli.__version__ == "2.2.1", "Expected Tomli 2.2.1")
        report = verify(Path(__file__).resolve().parent, args.crate_cache, args.rust_source, args.fetch)
    except (OSError, KeyError, ValueError, EOFError, tarfile.TarError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2))
