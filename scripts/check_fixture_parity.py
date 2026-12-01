#!/usr/bin/env python3
"""Check bundled synthetic FastEnd fixtures exactly match canonical bytes."""
from pathlib import Path
import stat
import sys

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ("fast-end.json", "fast-end-identical-retry.json", "fast-end-local-dependency.json",
            "fast-end-no-reason.json", "fast-end-no-reason-identical-retry.json")
CANONICAL = Path("Contracts/v1/fixtures")
BUNDLED = Path("frontend/Packages/ProductCore/Tests/DomainTypesTests/Fixtures")


class ParityError(Exception):
    """Missing, unsafe, unexpected or divergent fixture resources."""


def contained_regular_file(root: Path, relative: Path) -> Path:
    current = root
    for component in relative.parts:
        current = current / component
        info = current.lstat()
        if stat.S_ISLNK(info.st_mode):
            raise ParityError("Fixture paths must not contain symlinks.")
    if not stat.S_ISREG(current.lstat().st_mode):
        raise ParityError("Fixture must be a regular file.")
    return current


def check_parity(root: Path) -> None:
    try:
        resources = root / BUNDLED
        # Validate every component of the directory before enumerating it.
        current = root
        for component in BUNDLED.parts:
            current = current / component
            info = current.lstat()
            if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
                raise ParityError("Fixture resource directory is unsafe.")
        if {entry.name for entry in resources.iterdir()} != set(FIXTURES):
            raise ParityError("Bundled fixture names do not match the required set.")
        for name in FIXTURES:
            canonical = contained_regular_file(root, CANONICAL / name)
            bundled = contained_regular_file(root, BUNDLED / name)
            if canonical.read_bytes() != bundled.read_bytes():
                raise ParityError("Bundled fixture bytes differ from the canonical fixtures.")
    except OSError as error:
        raise ParityError("Fixture files are missing or unreadable.") from error


def main() -> int:
    try:
        check_parity(ROOT)
    except ParityError as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    print("PASS: bundled FastEnd fixtures match canonical bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
