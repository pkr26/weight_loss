#!/usr/bin/env python3
"""Verify the retained public JOSE archive and local cache without network."""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import tarfile

ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = Path(__file__).with_name("jose-6.2.18.tgz")
EXPECTED_TREE = "ef9938dfaf7909e3ea0f7477c66e8aced6cb00e3a187fc93ac42453b37fc1013"
EXPECTED_ARCHIVE = "sha512-doV4thUwgkrycJH4yLeqwTGIIZphHl+pk7CPReuMIhYhncmgzdko85MaCG4YQFTxqMFr1/oEH32tZuKKovcDEg=="


def file_hashes_from_archive(blob: bytes) -> dict[str, bytes]:
    files = {}
    with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as archive:
        for member in archive.getmembers():
            if member.isdir():
                continue
            path = PurePosixPath(member.name)
            if (not member.isfile() or not member.name.startswith("package/")
                    or ".." in path.parts or member.name[8:] in files):
                raise ValueError("Unsafe or duplicate archive member")
            data = archive.extractfile(member)
            if data is None:
                raise ValueError("Unreadable archive member")
            files[member.name[8:]] = hashlib.sha256(data.read()).digest()
    return files


def tree_hash(files: dict[str, bytes]) -> str:
    digest = hashlib.sha256()
    for name in sorted(files):
        digest.update(name.encode("utf-8") + b"\0" + files[name])
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=Path.home() / (
        "Library/Caches/weight-loss-dev-tools/foundation-deno-cache/npm/registry.npmjs.org/jose/6.2.18"))
    args = parser.parse_args()
    blob = ARCHIVE.read_bytes()
    actual_archive = "sha512-" + base64.b64encode(hashlib.sha512(blob).digest()).decode("ascii")
    lock = json.loads((ROOT / "backend/deno.lock").read_text())
    if actual_archive != EXPECTED_ARCHIVE or lock["npm"]["jose@6.2.18"]["integrity"] != EXPECTED_ARCHIVE:
        raise ValueError("Archive or frozen lock integrity mismatch")
    archive_files = file_hashes_from_archive(blob)
    cache_files = {}
    for path in args.cache.rglob("*"):
        if path.is_symlink():
            raise ValueError("Cached package contains a symlink")
        if path.is_file():
            cache_files[path.relative_to(args.cache).as_posix()] = hashlib.sha256(path.read_bytes()).digest()
    if len(archive_files) != 80 or archive_files != cache_files:
        raise ValueError("Cached package does not match archive contents")
    actual_tree = tree_hash(archive_files)
    if actual_tree != EXPECTED_TREE:
        raise ValueError("Canonical package tree digest mismatch")
    print("Archive SHA-512 equals frozen Deno lock: " + actual_archive)
    print("Matching regular files: " + str(len(archive_files)))
    print("Canonical package tree SHA-256: " + actual_tree)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
