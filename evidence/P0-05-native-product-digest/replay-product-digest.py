"""Replay the pinned MutantKit product digest on captured clean baseline products."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import runpy
import subprocess
import tarfile
import tempfile


SOURCE_COMMIT = "1e345263e36e1658adeed6ae919b7f5875a2601b"
SOURCE_ARCHIVE_SHA256 = "f9551ff76f2ca09123b43d275d48932477750bf947d751efb0c498eff9e8d1a1"
SOURCES = {
    "Sources/AppleBuildAdapters/AdapterSupport.swift": "c2ddf6e87494acefba634e3c814b4378ace07e458314c8ca7ff12328a5a48f4d",
    "Sources/AppleBuildAdapters/MachOCodeHash.swift": "aeec4fa9aa5dff83fa3113f12d4f56639fcad9625802ffd0108869e730d797ed",
    "Sources/MutationModel/Hashing.swift": "10aaee7b335f9b7b132c7731fbda0087ed232992d044a4586fa44bfee7aff034",
}
XCODE_VERSION = "Xcode 27.2\nBuild version 27B52\n"
HASH_PATTERN = r"sha256:[0-9a-f]{64}"
AREA = Path(__file__).resolve().parent


def stage_sources(archive_path, staging, require):
    with tarfile.open(archive_path, "r:gz") as archive:
        for path, expected in SOURCES.items():
            member = archive.getmember(f"mutantkit-{SOURCE_COMMIT}/{path}")
            require(member.isfile(), f"Expected a regular source file for {path}")
            with archive.extractfile(member) as stream:
                data = stream.read()
            require(hashlib.sha256(data).hexdigest() == expected, f"Source digest mismatch for {path}")
            (staging / Path(path).name).write_bytes(data)

    adapter = (staging / "AdapterSupport.swift").read_bytes()
    match = re.search(rb"(?m)^enum TestProductHasher \{\n([\s\S]*?)^\}\n", adapter)
    require(match is not None, "Expected the pinned product hasher source")
    source = b"import Foundation\nimport MutationModel\n\n" + match[0]
    (staging / "TestProductHasher.swift").write_bytes(source)


def run(*arguments):
    return subprocess.check_output([str(argument) for argument in arguments], timeout=90, text=True)


def compile_hasher(staging):
    object_file = staging / "Hashing.o"
    driver = staging / "replay-product-digest"
    swiftc = ("/usr/bin/xcrun", "--toolchain", "XcodeDefault", "--sdk", "macosx", "swiftc")
    run(*swiftc, "-parse-as-library", "-emit-object", "-emit-module", "-module-name", "MutationModel",
        "-emit-module-path", staging / "MutationModel.swiftmodule", staging / "Hashing.swift", "-o", object_file)
    run(*swiftc, "-I", staging, staging / "MachOCodeHash.swift", staging / "TestProductHasher.swift",
        AREA / "main.swift", object_file, "-o", driver)
    return driver


def replay(capture, source_archive, expected):
    support = runpy.run_path(AREA.parent / "P0-05-native-confirmed-campaign" / "capture-baseline.py")
    require, digest = support["require"], support["digest"]
    direct_file, tree_files = support["direct_file"], support["tree_files"]
    require(expected is None or re.fullmatch(HASH_PATTERN, expected), "Expected a MutantKit SHA-256 digest")
    capture_file = direct_file(capture / "capture.json")
    capture_hash = digest(capture_file)
    snapshot = json.loads(capture_file.read_text())
    require(isinstance(snapshot, dict), "Expected a baseline capture object")
    workspace = snapshot.get("original_workspace_path")
    require(isinstance(workspace, str) and Path(workspace).is_absolute() and str(Path(workspace)) == workspace
            and ".." not in Path(workspace).parts, "Expected the original absolute build workspace")
    require(snapshot["mutantkit_sha256"] == support["MUTANTKIT_SHA256"], "Captured MutantKit pin differs")
    products = capture / "clean-products"
    tree = tree_files(products)
    require(tree == snapshot["clean_product_files_sha256"], "The pristine product files differ from the capture")
    source_archive = direct_file(source_archive)
    require(digest(source_archive) == SOURCE_ARCHIVE_SHA256, "MutantKit source archive digest differs")
    require(run("/usr/bin/xcodebuild", "-version") == XCODE_VERSION, "Expected Xcode 27.2 build 27B52")
    with tempfile.TemporaryDirectory(prefix="native-product-digest.") as temporary:
        staging = Path(temporary)
        stage_sources(source_archive, staging, require)
        bridge = compile_hasher(staging)
        product_digest = run(bridge, products, workspace).strip()
    require(re.fullmatch(HASH_PATTERN, product_digest), "The pinned hasher did not return a product digest")
    require(tree_files(products) == tree and digest(direct_file(capture_file)) == capture_hash,
            "The baseline capture changed during replay")
    return {
        "mutantkit_source_commit": SOURCE_COMMIT,
        "mutantkit_sha256": snapshot["mutantkit_sha256"],
        "source_archive_sha256": SOURCE_ARCHIVE_SHA256,
        "source_file_sha256": SOURCES,
        "xcode": XCODE_VERSION.strip(),
        "capture_sha256": capture_hash,
        "original_workspace_path": workspace,
        "product_file_count": len(tree),
        "replayed_product_digest": product_digest,
        "expected_product_digest": expected,
        "matched_expected_digest": None if expected is None else product_digest == expected,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", required=True, type=Path)
    parser.add_argument("--source-archive", required=True, type=Path)
    parser.add_argument("--expected")
    args = parser.parse_args()
    try:
        report = replay(args.capture.absolute(), args.source_archive.absolute(), args.expected)
    except (KeyError, OSError, RuntimeError, ValueError, subprocess.SubprocessError, tarfile.TarError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2))
    return 1 if report["matched_expected_digest"] is False else 0


if __name__ == "__main__":
    raise SystemExit(main())
