#!/usr/bin/env python3
"""Run the current pinned, offline foundation checks; this is not a phase gate."""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
DENO_SHA256 = "d1e99265e5e6ee096c5780d88ff7d3e6cfdf33b1953a118b4889cab8ca6980ba"
JOSE_INTEGRITY = "sha512-doV4thUwgkrycJH4yLeqwTGIIZphHl+pk7CPReuMIhYhncmgzdko85MaCG4YQFTxqMFr1/oEH32tZuKKovcDEg=="
# Hashes sorted UTF-8 relative file names, NUL, then each file's SHA-256 bytes.
# Independently compared against the integrity-verified official npm archive.
JOSE_TREE_SHA256 = "ef9938dfaf7909e3ea0f7477c66e8aced6cb00e3a187fc93ac42453b37fc1013"
JOSE_FILE_COUNT = 80
SANDBOX_EXEC = "/usr/bin/sandbox-exec"


class PrerequisiteError(Exception):
    """A required local tool, lock, or cached dependency is unavailable."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def user_temp_is_safe(path: Path) -> bool:
    canonical = path.resolve()
    if not re.fullmatch(r"/private/var/folders/[A-Za-z0-9_-]{2}/[A-Za-z0-9_-]+/T", str(canonical)):
        return False
    info = canonical.stat()
    return stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid() and info.st_mode & 0o077 == 0


def probe(command: list[str], *, env: dict[str, str], cwd: Path) -> str:
    try:
        result = subprocess.run(offline_command(command, env["TMPDIR"]), cwd=cwd, env=env,
                                capture_output=True, text=True, check=False)
    except OSError as error:
        raise PrerequisiteError("Could not launch a required local tool.") from error
    if result.returncode:
        raise PrerequisiteError("A required local tool probe failed.")
    return result.stdout.strip()


def check_locks(root: Path) -> None:
    try:
        tools = json.loads((root / "config/prototype-tools.lock.json").read_text())
        pin = next(tool for tool in tools["tools"] if tool["id"] == "deno")
        apple = json.loads((root / "config/toolchain.P0-apple-ci.json").read_text())
        xcode = next(tool for tool in apple["tools"] if tool["id"] == "xcode")
        config = json.loads((root / "backend/deno.json").read_text())
        lock = json.loads((root / "backend/deno.lock").read_text())
        valid = (
            pin["version"] == "v2.9.8" and pin["binary_sha256"] == DENO_SHA256
            and xcode["expected"] == "Xcode 27.2\nBuild version 27B52"
            and config["imports"] == {"jose": "npm:jose@6.2.18"}
            and config["lock"]["frozen"] is True
            and set(config["lock"]) == {"frozen"}
            and set(config) == {"imports", "lock"}
            and lock["version"] == "5"
            and lock["specifiers"] == {"npm:jose@6.2.18": "6.2.18"}
            and lock["npm"]["jose@6.2.18"]["integrity"] == JOSE_INTEGRITY
            and set(lock["npm"]["jose@6.2.18"]) == {"integrity"}
            and set(lock["npm"]) == {"jose@6.2.18"}
            and lock["workspace"] == {"dependencies": ["npm:jose@6.2.18"]}
            and set(lock) == {"version", "specifiers", "npm", "workspace"}
        )
    except (OSError, ValueError, TypeError, KeyError, StopIteration) as error:
        raise PrerequisiteError("Pinned tool or Deno lock metadata is missing or invalid.") from error
    if not valid:
        raise PrerequisiteError("Pinned tool or Deno lock metadata changed; review it before running checks.")


def offline_command(command: list[str], scratch: str, *, restrict_writes: bool = True) -> list[str]:
    """Deny network; restrict writes where the selected tool supports it."""
    canonical = str(Path(scratch).resolve())
    if not re.fullmatch(r"/private/tmp/weight-loss-foundation-[A-Za-z0-9_-]+", canonical):
        raise PrerequisiteError("Unsafe foundation scratch path.")
    profile = '(version 1)(allow default)(deny network*)'
    if restrict_writes:
        profile += f'(deny file-write*)(allow file-write* (subpath "{canonical}"))'
    return [SANDBOX_EXEC, "-p", profile, *command]


def copy_jose_cache(cache: Path, destination: Path) -> None:
    """Copy only the pinned package; leave the caller's cache untouched."""
    source = cache.resolve()
    for component in ("npm", "registry.npmjs.org", "jose", "6.2.18"):
        source = source / component
        if source.is_symlink() or not source.is_dir():
            raise PrerequisiteError("Pinned JOSE package is absent or unsafe in the Deno cache.")
    count = size = 0
    for root, directories, files in os.walk(source, followlinks=False):
        for name in directories + files:
            path = Path(root) / name
            mode = path.lstat().st_mode
            if stat.S_ISLNK(mode) or not (stat.S_ISDIR(mode) or stat.S_ISREG(mode)):
                raise PrerequisiteError("Pinned JOSE cache contains an unsupported file.")
            count += 1
            if stat.S_ISREG(mode):
                size += path.stat().st_size
            if count > 10000 or size > 50 * 1024 * 1024:
                raise PrerequisiteError("Pinned JOSE cache exceeds the local check limit.")
    target = destination / "npm/registry.npmjs.org/jose/6.2.18"
    target.parent.mkdir(parents=True)
    shutil.copytree(source, target, symlinks=True)
    entries = list(target.rglob("*"))
    if any(path.is_symlink() for path in entries):
        raise PrerequisiteError("Pinned JOSE cache contains an unsupported file.")
    files = sorted((path for path in entries if path.is_file()), key=lambda path: path.relative_to(target).as_posix())
    digest = hashlib.sha256()
    for path in files:
        name = path.relative_to(target).as_posix()
        if not re.fullmatch(r"[A-Za-z0-9._/-]+", name):
            raise PrerequisiteError("Pinned JOSE cache contains an unsupported filename.")
        digest.update(name.encode("utf-8") + b"\0")
        digest.update(bytes.fromhex(sha256_file(path)))
    if len(files) != JOSE_FILE_COUNT or digest.hexdigest() != JOSE_TREE_SHA256:
        raise PrerequisiteError("Pinned JOSE cache content does not match the reviewed package.")


def package_has_no_dependencies(swift: Path, package: Path, env: dict[str, str], root: Path,
                                scratch: Path, *, expected_local: Path | None = None) -> bool:
    output = probe([str(swift), "package", "--disable-sandbox", "--package-path", str(package),
                    "--scratch-path", str(scratch), "--cache-path", str(scratch / "cache"),
                    "--config-path", str(scratch / "config"), "--security-path", str(scratch / "security"),
                    "--manifest-cache", "none", "dump-package"], env=env, cwd=root)
    try:
        manifest = json.loads(output)
        expected = [] if expected_local is None else [{"fileSystem": [{
            "identity": "productcore", "path": str(expected_local), "productFilter": None,
            "traits": [{"name": "default"}],
        }]}]
        return manifest["dependencies"] == expected
    except (ValueError, KeyError, TypeError) as error:
        raise PrerequisiteError("Could not inspect the Swift package manifest.") from error


def run_suite(label: str, command: list[str], *, env: dict[str, str], cwd: Path,
              restrict_writes: bool = True) -> bool:
    print(f"\n== {label} ==", flush=True)
    try:
        return subprocess.run(offline_command(command, env["TMPDIR"], restrict_writes=restrict_writes),
                              cwd=cwd, env=env, check=False).returncode == 0
    except OSError:
        print(f"FAIL: could not launch {label}", file=sys.stderr)
        return False


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--developer-dir", type=Path, help="Xcode Contents/Developer directory; defaults to xcode-select")
    parser.add_argument("--deno", type=Path, default=Path.home() / "Library/Caches/weight-loss-dev-tools/deno/v2.9.8/unpacked/deno")
    parser.add_argument("--deno-cache", type=Path, default=Path.home() / "Library/Caches/weight-loss-dev-tools/foundation-deno-cache")
    args = parser.parse_args(argv)
    if sys.version_info < (3, 9):
        print("FAIL: Python 3.9 or newer is required.", file=sys.stderr)
        return 2

    try:
        check_locks(ROOT)
        if not args.deno.is_file() or sha256_file(args.deno) != DENO_SHA256:
            raise PrerequisiteError("Pinned Deno 2.9.8 binary is missing or does not match its checksum.")
        if not args.deno_cache.is_dir():
            raise PrerequisiteError("Offline Deno dependency cache is missing; populate the pinned lock separately.")
        if not Path(SANDBOX_EXEC).is_file():
            raise PrerequisiteError("The macOS network-denial sandbox is unavailable.")
        with tempfile.TemporaryDirectory(prefix="weight-loss-foundation-", dir="/private/tmp") as directory, ExitStack() as cleanup:
            scratch = Path(directory)
            home = scratch / "home"
            home.mkdir(mode=0o700)
            isolated_cache = scratch / "deno-cache"
            copy_jose_cache(args.deno_cache, isolated_cache)
            env = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "HOME": str(home),
                   "TMPDIR": str(scratch), "LANG": "en_US.UTF-8", "DENO_NO_UPDATE_CHECK": "1",
                   "DENO_DIR": str(isolated_cache), "CLANG_MODULE_CACHE_PATH": str(scratch / "clang-cache")}
            # Foundation's NSTemporaryDirectory uses the OS per-user location,
            # even when TMPDIR is overridden. Synthetic store seams require that
            # location, so allocate a separate owned directory and remove it only
            # after the child test processes have exited.
            user_temp = Path(probe(["/usr/bin/getconf", "DARWIN_USER_TEMP_DIR"], env=env, cwd=ROOT))
            if not user_temp_is_safe(user_temp):
                raise PrerequisiteError("The macOS per-user temporary directory is unavailable or unsafe.")
            fixture_directory = Path(cleanup.enter_context(tempfile.TemporaryDirectory(
                prefix="weight-loss-foundation-fixtures-", dir=str(user_temp))))
            for variable, name in (("WL_P2_TEST_ROOT", "protected-fixtures"),
                                   ("WL_P2_ATOMIC_TEST_ROOT", "atomic-fixtures"),
                                   ("WL_GUEST_IDENTITY_TEST_ROOT", "identity-fixtures")):
                fixture_root = fixture_directory / name
                fixture_root.mkdir(mode=0o700)
                env[variable] = str(fixture_root)
            developer = args.developer_dir
            if developer is None:
                developer = Path(probe(["/usr/bin/xcode-select", "-p"], env=env, cwd=ROOT))
            developer = developer.resolve()
            env["DEVELOPER_DIR"] = str(developer)
            swift = developer / "Toolchains/XcodeDefault.xctoolchain/usr/bin/swift"
            xcode = developer / "usr/bin/xcodebuild"
            if not swift.is_file() or not xcode.is_file():
                raise PrerequisiteError("Selected Xcode developer directory is unavailable.")
            if probe([str(xcode), "-version"], env=env, cwd=ROOT) != "Xcode 27.2\nBuild version 27B52":
                raise PrerequisiteError("Xcode 27.2 build 27B52 is required.")
            if not re.search(r"\bApple Swift version 6\.4\.2(?:\s|$)",
                             probe([str(swift), "--version"], env=env, cwd=ROOT)):
                raise PrerequisiteError("The Xcode Swift 6.4.2 compiler is required.")
            if not probe([str(args.deno), "--version"], env=env, cwd=ROOT).startswith("deno 2.9.8 "):
                raise PrerequisiteError("Pinned Deno version verification failed.")
            cache_probe = scratch / "cache-probe.ts"
            cache_probe.write_text('import "jose";\n')
            try:
                probe([str(args.deno), "check", "--cached-only", "--frozen-lockfile",
                       "--config", str(ROOT / "backend/deno.json"), "--lock", str(ROOT / "backend/deno.lock"),
                       str(cache_probe)], env=env, cwd=ROOT / "backend")
            except PrerequisiteError as error:
                raise PrerequisiteError("Pinned JOSE dependency is unavailable in the offline Deno cache.") from error
            packages = [ROOT / "frontend/Packages/ProductCore", ROOT / "frontend/Packages/ProductDesign",
                        ROOT / "frontend/Packages/ProductData"]
            if not all(package_has_no_dependencies(swift, package, env, ROOT, scratch / f"manifest-{index}")
                       for index, package in enumerate(packages[:2])) or not package_has_no_dependencies(
                           swift, packages[2], env, ROOT, scratch / "manifest-2", expected_local=packages[0]):
                raise PrerequisiteError("Swift package dependencies changed; review and pin them before running offline.")

            python = str(Path(sys.executable).resolve())
            fixture = ROOT / "Contracts/v1/fixtures/fast-end.json"
            shared = ROOT / "backend/supabase/functions/_shared"
            checks = [
                ("Plan structure", [python, "-I", "-B", str(ROOT / "scripts/validate_plan.py")], ROOT, True),
                ("Contract fixtures", [python, "-I", "-B", str(ROOT / "scripts/validate_contracts.py")], ROOT, True),
                ("Bundled fixture parity", [python, "-I", "-B", str(ROOT / "scripts/check_fixture_parity.py")], ROOT, True),
                ("Contract negative tests", [python, "-I", "-B", "-m", "unittest", "discover", "-s", str(ROOT / "scripts/tests"), "-p", "test_validate_contracts.py"], ROOT, True),
                ("Fixture parity guard tests", [python, "-I", "-B", "-m", "unittest", "discover", "-s", str(ROOT / "scripts/tests"), "-p", "test_fixture_parity.py"], ROOT, True),
                ("Entrypoint guard tests", [python, "-I", "-B", "-m", "unittest", "discover", "-s", str(ROOT / "scripts/tests"), "-p", "test_check_foundation.py"], ROOT, True),
            ]
            for index, package in enumerate(packages):
                build_root = scratch / f"swift-{index}"
                checks.append((package.name, [str(swift), "test", "--package-path", str(package),
                    "--scratch-path", str(build_root), "--cache-path", str(build_root / "cache"),
                    "--config-path", str(build_root / "config"), "--security-path", str(build_root / "security"),
                    "--manifest-cache", "none", "--skip-update", "--disable-automatic-resolution",
                    "--disable-prefetching", "--disable-sandbox"], ROOT, False))
            checks.append(("Deno backend unit tests", [str(args.deno), "test", "--cached-only",
                "--frozen-lockfile", "--no-prompt", "--deny-net", "--deny-env", "--deny-run", "--deny-write",
                f"--allow-read={fixture}", "--config", str(ROOT / "backend/deno.json"),
                "--lock", str(ROOT / "backend/deno.lock"),
                str(shared / "raw_json_test.ts"), str(shared / "read_json_body_test.ts"),
                str(shared / "verify_identity_test.ts"),
                str(shared / "session_status_test.ts"),
                str(shared / "authenticate_request_test.ts")], ROOT / "backend", True))
            for label, command, cwd, restrict_writes in checks:
                if not run_suite(label, command, env=env, cwd=cwd, restrict_writes=restrict_writes):
                    print(f"FAIL: {label}; subsequent checks were not run.", file=sys.stderr)
                    return 1
    except (PrerequisiteError, OSError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 2
    print("\nPASS: offline foundation checks. UI, device, database integration, mutation and phase gates remain unverified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
