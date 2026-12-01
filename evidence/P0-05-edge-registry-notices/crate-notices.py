"""Collect checksummed source notices for the witnessed Edge crates.io packages."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tarfile
import tempfile
from typing import NamedTuple
from urllib.parse import quote

import tomli


WITNESS_SHA = "417dc3b3fb3555f04b6ed799091ddcdeb42a4cae14312511fe8a54160492c7a7"
LOCK_SHA = "e64891d7b2aa7bba1f5356a03e6a23ec3766858b770ad365d67d363fb8bd9d0c"
EDGE_SHA = "43175d385f8ba76be634c0f37857a5744dc92b275b4b3c9f45abbbee8cef97b9"
REGISTRY = "registry+https://github.com/rust-lang/crates.io-index"
DOWNLOAD_ORIGIN = "https://static.crates.io/crates"
PACKAGE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")
PACKAGE_VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+(?:[-+][A-Za-z0-9][A-Za-z0-9.+-]*)?")
SHA256 = re.compile(r"[a-f0-9]{64}")
NOTICE_NAME = re.compile(r"(?:licen[cs]e|copying|notice|copyright|unlicense|third[-_ ]?party)(?:$|[. _+-])")
CODE_SUFFIXES = {".rs", ".c", ".cc", ".cpp", ".h", ".hpp", ".js", ".ts", ".py"}


class Package(NamedTuple):
    name: str
    version: str
    checksum: str

    @property
    def identity(self):
        return f"{self.name}-{self.version}"

    @property
    def archive_name(self):
        return f"{self.identity}.crate"

    @property
    def url(self):
        return f"{DOWNLOAD_ORIGIN}/{quote(self.name, safe='')}/{quote(self.version, safe='')}/download"


def require(condition, description):
    if not condition:
        raise ValueError(description)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_pinned_gzip(path, expected):
    with gzip.open(path, "rb") as stream:
        data = stream.read()
    require(digest(data) == expected, f"Digest mismatch for {path.name}")
    return data


def read_inventory(evidence):
    source = evidence / "P0-05-edge-rust-linkage"
    lock = tomli.loads(read_pinned_gzip(source / "Cargo.lock.gz", LOCK_SHA).decode())
    report = json.loads(read_pinned_gzip(source / "witnesses.json.gz", WITNESS_SHA))
    require(report["elf"]["executable_sha256"] == EDGE_SHA and report["cargo_lock_sha256"] == LOCK_SHA,
            "Rust witnesses and source lock must describe the exact Edge executable")
    locked = {(row["name"], row["version"]): row["checksum"]
              for row in lock["package"] if row.get("source") == REGISTRY}
    packages = []
    for row in report["attribution"]["witnesses"]:
        if row["category"] != "crates_io":
            continue
        info = row["identity_details"]
        package = Package(info["name"], info["version"], info["checksum"])
        require(PACKAGE_NAME.fullmatch(package.name) and PACKAGE_VERSION.fullmatch(package.version)
                and SHA256.fullmatch(package.checksum), f"Invalid package identity for {row['identity']}")
        require(info["source"] == REGISTRY and row["identity"] == package.identity
                and locked.get((package.name, package.version)) == package.checksum,
                f"Registry witness differs from Cargo.lock for {package.identity}")
        packages.append(package)
    require(len(packages) == len({package.identity for package in packages}) == 430 and len(locked) == 813,
            "Registry witness inventory differs from the approved evidence")
    return sorted(packages), len(locked)


def load_archive(path, expected):
    require(path.is_file() and not path.is_symlink(), f"Expected a regular crate archive at {path.name}")
    data = path.read_bytes()
    require(digest(data) == expected, f"Cargo.lock checksum mismatch for {path.name}")
    return data


def fetch_archive(cache, package):
    target = cache / package.archive_name
    if os.path.lexists(target):
        load_archive(target, package.checksum)
        return "cached"
    with tempfile.NamedTemporaryFile(dir=cache, prefix=f".{package.identity}.", suffix=".part", delete=False) as file:
        temporary = Path(file.name)
    try:
        subprocess.run([
            "curl", "--disable", "--fail", "--silent", "--show-error", "--location", "--proto", "=https",
            "--proto-redir", "=https", "--retry", "2", "--connect-timeout", "15", "--max-time", "90",
            "--output", str(temporary), package.url,
        ], check=True, capture_output=True, text=True)
        load_archive(temporary, package.checksum)
        try:
            os.link(temporary, target)
        except FileExistsError:
            load_archive(target, package.checksum)
        return "downloaded"
    finally:
        temporary.unlink(missing_ok=True)


def fetch(cache, packages):
    cache.mkdir(parents=True, exist_ok=True)

    def attempt(package):
        try:
            return fetch_archive(cache, package), ""
        except subprocess.CalledProcessError as error:
            return "failed", error.stderr.strip()
        except (OSError, ValueError) as error:
            return "failed", str(error)

    failed = []
    with ThreadPoolExecutor(max_workers=6) as pool:
        for package, (state, detail) in zip(packages, pool.map(attempt, packages)):
            print(f"{state}\t{package.identity}\t{detail}", file=sys.stderr, flush=True)
            if state == "failed":
                failed.append(package.identity)
    require(not failed, "Unavailable verified crate archives: " + ", ".join(failed))


def crate_members(archive, package):
    members = {}
    for entry in archive:
        path = PurePosixPath(entry.name)
        require(path.parts and not path.is_absolute() and ".." not in path.parts
                and path.parts[0] == package.identity, f"Unexpected crate member path {entry.name!r}")
        if len(path.parts) == 1:
            require(entry.isdir(), "The crate root must be a directory")
            continue
        relative = PurePosixPath(*path.parts[1:]).as_posix()
        require(relative not in members, f"Duplicate crate member {relative!r}")
        members[relative] = entry
    return members


def read_member(archive, entry):
    require(entry.isfile(), f"Expected a regular file for {entry.name}")
    with archive.extractfile(entry) as stream:
        data = stream.read()
    require(len(data) == entry.size, f"Incomplete crate member {entry.name}")
    return data


def is_named_notice(relative):
    path = PurePosixPath(relative.casefold())
    return path.suffix not in CODE_SUFFIXES and (
        NOTICE_NAME.match(path.name) is not None
        or any(part in {"licenses", "licences"} for part in path.parts[:-1])
    )


def declared_notice_path(value):
    if value is None:
        return None
    path = PurePosixPath(value)
    if not path.parts or path.is_absolute() or ".." in path.parts:
        return None
    return path.as_posix()


def inspect_archive(cache, package):
    encoded = load_archive(cache / package.archive_name, package.checksum)
    notices = []
    blobs = {}
    with tarfile.open(fileobj=BytesIO(encoded), mode="r:gz") as archive:
        members = crate_members(archive, package)
        manifest_bytes = read_member(archive, members["Cargo.toml"])
        metadata = tomli.loads(manifest_bytes.decode())["package"]
        require((metadata["name"], metadata["version"]) == (package.name, package.version),
                "Packaged manifest name and version must match Cargo.lock")
        license_expression = metadata.get("license")
        license_file = metadata.get("license-file")
        repository = metadata.get("repository")
        require(all(value is None or isinstance(value, str) for value in (license_expression, license_file)),
                "Packaged license declarations must be strings")
        require(repository is None or isinstance(repository, str), "Packaged repository must be a string")
        packaged_vcs_info = None
        if ".cargo_vcs_info.json" in members:
            vcs_bytes = read_member(archive, members[".cargo_vcs_info.json"])
            publisher_fields = json.loads(vcs_bytes)
            require(isinstance(publisher_fields, dict), "Packaged VCS metadata must be an object")
            packaged_vcs_info = {"sha256": digest(vcs_bytes), "publisher_fields": publisher_fields}
        explicit = declared_notice_path(license_file)
        explicit_entry = members.get(explicit)
        if license_file is None:
            explicit_state = "not_declared"
        elif explicit is None:
            explicit_state = "invalid_path"
        elif explicit_entry is None:
            explicit_state = "missing"
        else:
            explicit_state = "regular" if explicit_entry.isfile() else "not_regular"

        for relative, entry in sorted(members.items()):
            if relative != explicit and (entry.isdir() or not is_named_notice(relative)):
                continue
            row = {"path": relative, "declared": relative == explicit, "regular": entry.isfile()}
            if entry.isfile():
                data = read_member(archive, entry)
                checksum = digest(data)
                row.update(bytes=len(data), sha256=checksum)
                blobs[checksum] = data
            notices.append(row)

    return {
        "name": package.name, "version": package.version, "source": REGISTRY,
        "archive_url": package.url, "archive_sha256": package.checksum, "archive_bytes": len(encoded),
        "cargo_manifest_sha256": digest(manifest_bytes), "repository": repository,
        "packaged_vcs_info": packaged_vcs_info, "license_expression": license_expression,
        "license_file": license_file, "license_file_status": explicit_state, "notice_candidates": notices,
    }, blobs


def scan(cache, packages, locked_count):
    rows = {}
    blobs = {}
    errors = {}
    for package in packages:
        try:
            row, package_blobs = inspect_archive(cache, package)
        except (KeyError, OSError, ValueError, EOFError, tarfile.TarError) as error:
            errors[package.identity] = str(error)
            continue
        rows[package.identity] = row
        blobs.update(package_blobs)
    return {
        "executable_sha256": EDGE_SHA, "witness_report_sha256": WITNESS_SHA, "cargo_lock_sha256": LOCK_SHA,
        "locked_registry_packages": locked_count, "witnessed_registry_packages": len(packages),
        "verified_archives": len(rows), "archive_failures": errors,
        "no_license_declaration": [key for key, value in rows.items()
                                   if not (value["license_expression"] or value["license_file"])],
        "unresolved_declared_notice": [key for key, value in rows.items()
                                       if value["license_file_status"] in {"invalid_path", "missing", "not_regular"}],
        "no_notice_candidate_bytes": [key for key, value in rows.items()
                                      if not any(notice["regular"] for notice in value["notice_candidates"])],
        "packages": rows,
        "notice_blobs_base64": {checksum: base64.b64encode(blobs[checksum]).decode("ascii")
                                for checksum in sorted(blobs)},
        "complete_link_inventory": False, "image_notice_delivery_verified": False,
        "publisher_signature_verified": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--fetch", action="store_true", help="Download or verify cache inputs without scanning them")
    args = parser.parse_args()
    try:
        require(tomli.__version__ == "2.2.1", "Expected Tomli 2.2.1")
        packages, locked_count = read_inventory(Path(__file__).resolve().parent.parent)
        if args.fetch:
            fetch(args.cache, packages)
            return
        report = scan(args.cache, packages, locked_count)
    except (KeyError, OSError, ValueError, EOFError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2))
    if report["archive_failures"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
