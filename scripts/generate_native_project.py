"""Generate the app project with the XcodeGen release pinned in the repository."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile


ROOT = Path(__file__).resolve().parents[1]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(65_536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    try:
        lock = json.loads((ROOT / "config/prototype-tools.lock.json").read_text())
        pin = next(tool for tool in lock["tools"] if tool["id"] == "xcodegen")
        cache = Path.home() / "Library/Caches/weight-loss-dev-tools/xcodegen"
        default_archive = cache / pin["version"] / "xcodegen.zip"
        archive = Path(os.environ.get("FASTING_XCODEGEN_ARCHIVE", str(default_archive))).expanduser()

        with tempfile.TemporaryDirectory(prefix="fasting-xcodegen-") as directory:
            scratch = Path(directory)
            snapshot = scratch / "xcodegen.zip"
            shutil.copyfile(archive, snapshot)
            if sha256(snapshot) != pin["artifact_sha256"]:
                raise ValueError(f"XcodeGen archive checksum differs from the lock for {archive}.")
            with zipfile.ZipFile(snapshot) as release:
                release.extractall(scratch)
            executable = scratch / "xcodegen/bin/xcodegen"
            if sha256(executable) != pin["binary_sha256"]:
                raise ValueError("Extracted XcodeGen binary checksum differs from the lock.")
            executable.chmod(0o700)
            command = [str(executable), "generate", "--spec", "frontend/project.yml", "--project", "frontend"]
            return subprocess.run(command, cwd=ROOT, check=False).returncode
    except (OSError, ValueError, TypeError, KeyError, StopIteration, zipfile.BadZipFile) as error:
        print(f"Native project generation failed: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
