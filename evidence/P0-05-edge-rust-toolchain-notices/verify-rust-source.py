"""Verify release source and notices for the six witnessed Edge Rust libraries."""
import argparse
import base64
import configparser
import gzip
import hashlib
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import runpy
import tarfile

import tomli


VERSION = "1.82.0 (f6e511eec 2024-10-15)"
COMMIT = "f6e511eec7342f59a25f7c0534f1dbea00d01b14"
MANIFEST_SHA = "c8cb926f97903cefdb1eff8171ffd44bc2d531b7ff1bfd0c49f88fc018623e99"
MANIFEST_URL = "https://static.rust-lang.org/dist/channel-rust-1.82.0.toml"
ARCHIVE_SHA = "24c11d16c22a778610c2d9eb9c18655334f0155412fd7181b8bb48f574331f55"
ARCHIVE_URL = "https://static.rust-lang.org/dist/2024-10-17/rust-src-1.82.0.tar.xz"
ARTIFACT_RECEIPT_SHA = "b05c45c544845116df7d59b8bb38e91a52a1f917b087c1cebd16ecf403d99416"
WITNESS_SHA = "417dc3b3fb3555f04b6ed799091ddcdeb42a4cae14312511fe8a54160492c7a7"
GIT_PACKET_SHA = "cdbfeaa78bca647435898fdd7f9cf290b6fb51d804fb9ba96c3e65aaca1ce2f4"
SRC_PREFIX = "rust-src/lib/rustlib/src/rust/"
SUBMODULES = {
    "backtrace": ("rust-lang/backtrace-rs", "230570f2dac80a601f5c0b30da00cc9480bd35eb"),
    "stdarch": ("rust-lang/stdarch", "d9466edb4c53cece8686ee6e17b028436ddf4151"),
}
LIBRARIES = {"alloc", "backtrace", "core", "panic_unwind", "std", "stdarch"}
MANIFEST_DIRS = ["alloc", "backtrace", "core", "panic_unwind", "std", "stdarch/crates/core_arch",
                 "stdarch/crates/std_detect"]
ROOT_NOTICES = {"COPYRIGHT", "LICENSE-APACHE", "LICENSE-MIT"}


def require(condition, description):
    if not condition:
        raise ValueError(description)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def read_pinned(path, expected):
    raw = gzip.decompress(path.read_bytes())
    require(sha256(raw) == expected, f"Digest mismatch for {path.name}")
    return raw


def release_manifest(area):
    raw = read_pinned(area / "rust-release-manifest.toml.gz", MANIFEST_SHA)
    data = tomli.loads(raw.decode())
    require(data["date"] == "2024-10-17", "Unexpected Rust release date")
    for name in ("rust-src", "rustc"):
        package = data["pkg"][name]
        require(package["version"] == VERSION and package["git_commit_hash"] == COMMIT,
                f"Rust release identity differs for {name}")
    source = data["pkg"]["rust-src"]["target"]["*"]
    require(source["available"] is True and source["xz_url"] == ARCHIVE_URL and source["xz_hash"] == ARCHIVE_SHA,
            "Rust source archive URL or hash differs from the approved release")
    return len(raw)


def release_sidecars(area, manifest_bytes, archive_bytes):
    receipt_bytes = (area / "release-artifacts.json").read_bytes()
    require(sha256(receipt_bytes) == ARTIFACT_RECEIPT_SHA, "Rust release artifact receipt differs")
    receipt = json.loads(receipt_bytes)
    require(receipt["date"] == "2024-10-17" and receipt["detached_signatures_verified"] is False,
            "Unexpected release date or signature claim")
    signatures = {}
    for key, url, digest, size in (
        ("manifest", MANIFEST_URL, MANIFEST_SHA, manifest_bytes),
        ("source_archive", ARCHIVE_URL, ARCHIVE_SHA, archive_bytes),
    ):
        entry = receipt[key]
        filename = url.rsplit("/", 1)[1]
        require(entry["url"] == url and entry["sha256"] == digest and entry["bytes"] == size
                and entry["detached_checksum_matches"] is True, f"Release artifact identity differs for {filename}")
        checksum = (area / (filename + ".sha256")).read_bytes()
        require(sha256(checksum) == entry["detached_checksum_sha256"]
                and checksum.decode().split() == [digest, filename], f"Detached checksum differs for {filename}")
        signature = (area / (filename + ".asc")).read_bytes()
        require(sha256(signature) == entry["detached_signature_sha256"], f"Detached signature bytes differ for {filename}")
        signatures[filename] = entry["detached_signature_sha256"]
    return signatures


def git_trees(area, upstream, git_tools):
    packet = json.loads(read_pinned(area / "source-git-packet.json.gz", GIT_PACKET_SHA))
    blobs = {key: base64.b64decode(raw, validate=True) for key, raw in packet["blobs_base64"].items()}
    require(all(sha256(raw) == key for key, raw in blobs.items()), "Rust Git packet blob checksum differs")
    sources = {"rust": ("rust-lang/rust", COMMIT), **SUBMODULES}
    require(set(packet["groups"]) == {f"github/{repo}/{rev}" for repo, rev in sources.values()},
            "Rust Git repository inventory differs")
    result = {}
    for name, (repo, revision) in sources.items():
        key = f"github/{repo}/{revision}"
        group = packet["groups"][key]
        require(group["commit"]["method"] == "git_object", f"Expected raw Git commit for {repo}")
        trees, _ = upstream["verify_group"](key, group, blobs, git_tools["git_hash"], git_tools["tree_hash"])
        result[name] = trees
    modules = blobs[packet["gitmodules_sha256"]]
    require(result["rust"][""][".gitmodules"] == (0o100644, git_tools["git_hash"]("blob", modules)),
            "Rust .gitmodules differs from the pinned tree")
    config = configparser.ConfigParser(interpolation=None)
    config.read_string(modules.decode())
    for name, (repo, revision) in SUBMODULES.items():
        submodule_path = f"library/{name}"
        section = config[f'submodule "{submodule_path}"']
        require(section["path"] == submodule_path and section["url"] == f"https://github.com/{repo}.git"
                and result["rust"]["library"][name] == (0o160000, revision), f"Gitlink differs for {name}")
    return result


def bound_source(archive_path, raw, trees, git_hash):
    path = archive_path.removeprefix(SRC_PREFIX)
    source = "rust"
    for module in SUBMODULES:
        stem = f"library/{module}/"
        if path.startswith(stem):
            source, path = module, path.removeprefix(stem)
            break
    parent, _, name = path.rpartition("/")
    mode, expected = trees[source][parent][name]
    require(mode in {0o100644, 0o100755} and git_hash("blob", raw) == expected,
            f"Released source differs from the Git blob for {archive_path}")
    return {"source": source, "git_path": path, "git_blob": expected, "sha256": sha256(raw), "bytes": len(raw)}


def scan_artifact(archive, witnesses, trees, collector, git_hash):
    root = collector["Package"]("rust-src", "1.82.0", ARCHIVE_SHA)
    names = collector["crate_members"](archive, root)

    def read(path):
        return collector["read_member"](archive, names[path])

    def bind(path):
        raw = read(path)
        return raw, bound_source(path, raw, trees, git_hash)

    require(read("git-commit-hash").decode().strip() == COMMIT
            and read("version").decode().strip() == VERSION and read("components").splitlines() == [b"rust-src"],
            "Rust archive markers differ from the witnessed toolchain")
    libraries = {}
    text_start, text_end = witnesses["elf"]["text_start"], witnesses["elf"]["text_end"]
    for row in witnesses["attribution"]["witnesses"]:
        if row["category"] != "rust_toolchain":
            continue
        library = row["identity_details"]["library"]
        witness = row["witness"]
        prefix = f"/rustc/{COMMIT}/library/{library}/"
        require(row["identity"] == f"{COMMIT}/{library}" and witness["file"].startswith(prefix)
                and library not in libraries, "Rust source witness differs from the approved toolchain")
        address, end_address = witness["address"], witness["end_address"]
        require(text_start <= address < end_address <= text_end,
                f"Witness address interval is outside executable text for {library}")
        path = SRC_PREFIX + f"library/{library}/" + witness["file"].removeprefix(prefix)
        raw, proof = bind(path)
        lines = raw.splitlines(keepends=True)
        index = witness["line"]
        require(1 <= index <= len(lines), f"Source line is outside {path}")
        libraries[library] = {"archive_path": path, **proof, "line": index, "line_sha256": sha256(lines[index - 1]),
                              "address": address, "end_address": end_address}
    require(libraries.keys() == LIBRARIES, "Rust library witness inventory differs")

    manifests = {}
    for directory in MANIFEST_DIRS:
        path = f"{SRC_PREFIX}library/{directory}/Cargo.toml"
        raw, proof = bind(path)
        package = tomli.loads(raw.decode())["package"]
        require(package["license"] == "MIT OR Apache-2.0", f"Unexpected source declaration for {path}")
        manifests[path] = {**proof, "name": package["name"], "version": package["version"], "license": package["license"]}

    notices = {}
    notice_blobs = {}
    other = []
    for path, entry in sorted(names.items()):
        if not entry.isfile() or not collector["is_named_notice"](path):
            continue
        selected = path in ROOT_NOTICES or path.startswith(tuple(f"{SRC_PREFIX}library/{name}/" for name in SUBMODULES))
        if selected:
            raw, proof = bind(path)
            notices[path] = proof
            notice_blobs[proof["sha256"]] = base64.b64encode(raw).decode("ascii")
        else:
            other.append(path)
    require(len(notices) == 11 and ROOT_NOTICES <= notices.keys(), "Rust notice inventory differs")
    return libraries, manifests, notices, notice_blobs, other


def verify(area, archive_path):
    manifest_bytes = release_manifest(area)
    evidence = area.parent
    witnesses = json.loads(read_pinned(evidence / "P0-05-edge-rust-linkage/witnesses.json.gz", WITNESS_SHA))
    collector = runpy.run_path(evidence / "P0-05-edge-registry-notices/crate-notices.py")
    upstream = runpy.run_path(evidence / "P0-05-edge-registry-upstream-notices/verify-upstream.py")
    git_tools = runpy.run_path(evidence / "P0-05-edge-v8-notices/verify-notices.py")
    trees = git_trees(area, upstream, git_tools)
    compressed = collector["load_archive"](archive_path, ARCHIVE_SHA)
    signatures = release_sidecars(area, manifest_bytes, len(compressed))
    with tarfile.open(fileobj=BytesIO(compressed), mode="r:xz") as archive:
        libraries, manifests, notices, blobs, other = scan_artifact(archive, witnesses, trees, collector, git_tools["git_hash"])
    return {"executable_sha256": witnesses["elf"]["executable_sha256"], "release_manifest_sha256": MANIFEST_SHA,
            "release_source_sha256": ARCHIVE_SHA, "official_source_url": ARCHIVE_URL, "rust_commit": COMMIT,
            "release_artifact_receipt_sha256": ARTIFACT_RECEIPT_SHA, "detached_signature_sha256": signatures,
            "source_git_packet_sha256": GIT_PACKET_SHA, "trees_checked": sum(len(value) for value in trees.values()),
            "library_witnesses": libraries, "source_manifests": manifests, "notices": notices,
            "notice_blobs_base64": blobs, "other_archive_notice_paths": other,
            "complete_toolchain_attribution": False, "image_notice_delivery_verified": False,
            "rust_publisher_signature_verified": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    args = parser.parse_args()
    try:
        require(tomli.__version__ == "2.2.1", "Expected Tomli 2.2.1")
        report = verify(Path(__file__).resolve().parent, args.archive)
    except (OSError, KeyError, ValueError, EOFError, configparser.Error, tarfile.TarError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2))
