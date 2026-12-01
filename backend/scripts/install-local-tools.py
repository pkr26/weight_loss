#!/usr/bin/env python3
"""Stage pinned macOS arm64 development binaries under a task-only /tmp path."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile
import urllib.request

TARGET = Path("/tmp/wlp1-toolchain")
PINS = {
    "colima": "980ad8bf61a4ca370243f4cb41401a61276dcd2c2502bee7b9b86f9250169f34",
    "limactl": "f19a4fca3875e1017a5285672be4a62699c1e55918fb6a7afce86a14199e10d9",
    "docker": "03a3ffd8b6966ca34a4c62f0479e61cbe2846900a2a14acdd557f8535a2f4b77",
    "supabase": "8bcf9b109b24094feaf89e35c2d10d01d3dde50cc2a960116bd151537c2908c4",
}


def digest(path: Path) -> str:
    result = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def verify(path: Path, expected: str) -> None:
    if not path.is_file() or digest(path) != expected:
        raise RuntimeError("Pinned development tool verification failed.")


def download(url: str, destination: Path, expected: str, token: str | None = None) -> None:
    headers = {"User-Agent": "weight-loss-local-bootstrap"}
    if token is not None:
        headers["Authorization"] = "Bearer " + token
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=120) as response, destination.open("wb") as target:
        total = 0
        for chunk in iter(lambda: response.read(1024 * 1024), b""):
            total += len(chunk)
            if total > 128 * 1024 * 1024:
                raise RuntimeError("Pinned development archive exceeds its size limit.")
            target.write(chunk)
    verify(destination, expected)


def verify_installed(directory: Path) -> None:
    for name, expected in PINS.items():
        verify(directory / "bin" / name, expected)


def main() -> None:
    if platform.system() != "Darwin" or platform.machine() != "arm64":
        raise RuntimeError("This task-local bootstrap supports macOS arm64 only.")
    if TARGET.exists() or TARGET.is_symlink():
        if TARGET.is_symlink() or not TARGET.is_dir():
            raise RuntimeError("The task tool path is not a directory.")
        verify_installed(TARGET)
        print("Pinned task-local tools are already present.")
        return

    with tempfile.TemporaryDirectory(prefix="wlp1-tools-", dir="/tmp") as scratch:
        stage = Path(scratch) / "stage"
        stage.mkdir(mode=0o700)
        downloads = Path(scratch) / "downloads"
        downloads.mkdir(mode=0o700)
        download("https://github.com/abiosoft/colima/releases/download/v0.10.3/colima-Darwin-arm64",
                 downloads / "colima", PINS["colima"])
        download("https://github.com/lima-vm/lima/releases/download/v2.2.0/lima-2.2.0-Darwin-arm64.tar.gz",
                 downloads / "lima.tgz", "bbdef91774885a0d05f7b048c4eb89ae2bcf3a0c252ae7ca7934e63df76d93c3")
        download("https://github.com/supabase/cli/releases/download/v2.118.0/supabase_2.118.0_darwin_arm64.tar.gz",
                 downloads / "supabase.tgz", "201a4613c60700c0d6fed07528344c27ad6556cd9c50d2c313c1672094f37477")
        with urllib.request.urlopen("https://ghcr.io/token?scope=repository:homebrew/core/docker:pull", timeout=30) as response:
            token = json.load(response)["token"]
        docker_digest = "dd87549832caa868fc769b2ddc9a0142297af04f741685f1e6213c459525ca57"
        download("https://ghcr.io/v2/homebrew/core/docker/blobs/sha256:" + docker_digest,
                 downloads / "docker.tgz", docker_digest, token)
        subprocess.run(["tar", "-xzf", str(downloads / "lima.tgz"), "-C", str(stage)], check=True)
        subprocess.run(["tar", "-xzf", str(downloads / "docker.tgz"), "-C", str(stage)], check=True)
        supabase = Path(scratch) / "supabase"
        supabase.mkdir(mode=0o700)
        subprocess.run(["tar", "-xzf", str(downloads / "supabase.tgz"), "-C", str(supabase)], check=True)
        shutil.copy2(downloads / "colima", stage / "bin" / "colima")
        shutil.copy2(supabase / "supabase", stage / "bin" / "supabase")
        (stage / "bin" / "docker").symlink_to("../docker/29.5.2/bin/docker")
        for name in PINS:
            (stage / "bin" / name).chmod(0o755)
        verify_installed(stage)
        # mkdir is an atomic no-overwrite claim; a partial installation is left
        # for inspection instead of deleting or replacing an existing path.
        TARGET.mkdir(mode=0o700)
        for child in stage.iterdir():
            os.rename(child, TARGET / child.name)
    print("Verified task-local development tools are ready.")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        # Avoid printing request headers or environment values on failure.
        raise SystemExit("Task-local tool installation failed; existing paths were not overwritten.") from None
