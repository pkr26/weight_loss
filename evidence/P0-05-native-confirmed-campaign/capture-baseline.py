"""Retain completed baseline evidence before the confirmed campaign removes its sandbox."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


BINARIES = (
    "NavigationStudy.app/NavigationStudy",
    "NavigationStudy.app/NavigationStudy.debug.dylib",
    "NavigationStudyUITests-Runner.app/NavigationStudyUITests-Runner",
    "NavigationStudyUITests-Runner.app/PlugIns/NavigationStudyUITests.xctest/NavigationStudyUITests",
)
TARGET_PREFIX = "NavigationStudyUITests/"
TEST_URL_PREFIX = "test://com.apple.xcode/NavigationStudy/"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def direct_file(path):
    require(path.is_file() and path == path.resolve(strict=True), f"Expected regular file: {path}")
    return path


def bundle_files(bundle):
    require(bundle.is_dir() and bundle == bundle.resolve(strict=True), "Expected direct baseline result bundle")
    files = {}
    for path in sorted(bundle.rglob("*")):
        require(not path.is_symlink(), f"Unexpected link in result bundle: {path}")
        if not path.is_dir():
            files[str(path.relative_to(bundle))] = digest(direct_file(path))
    require(bool(files), "The baseline result bundle is empty")
    return files


def declared_methods(run):
    roster = direct_file(run / "declared-debug-tests.txt").read_text().splitlines()
    require(bool(roster) and len(set(roster)) == len(roster)
            and all(re.fullmatch(r"NavigationStudyUITests/NavigationStudyUITests/test\w+", row) for row in roster),
            "Invalid frozen Debug method roster")
    return set(roster)


def test_cases(nodes):
    for node in nodes:
        if node["nodeType"] == "Test Case":
            yield node
        yield from test_cases(node.get("children", []))


def verify_roster(summary, tests, expected):
    require(summary.get("result") == "Passed"
            and summary.get("totalTestCount") == summary.get("passedTests") == len(expected)
            and all(summary.get(key) == 0 for key in ("failedTests", "skippedTests", "expectedFailures"))
            and summary.get("runtimeWarnings") == [], "The retained baseline did not pass cleanly")
    passed = []
    for case in test_cases(tests["testNodes"]):
        url = case["nodeIdentifierURL"]
        name = case["nodeIdentifier"]
        require(url.startswith(TEST_URL_PREFIX) and case["result"] == "Passed"
                and name == url.removeprefix(TEST_URL_PREFIX + TARGET_PREFIX) + "()",
                "Invalid or unsuccessful baseline method result")
        passed.append(url.removeprefix(TEST_URL_PREFIX))
    require(len(passed) == len(expected) and set(passed) == expected, "The baseline method roster differs")
    return sorted(passed)


def export_tests(bundle, folder):
    exports = []
    for kind in ("summary", "tests"):
        command = ["xcrun", "xcresulttool", "get", "test-results", kind, "--path", str(bundle)]
        result = subprocess.check_output(command, timeout=45)
        (folder / f"{kind}.json").write_bytes(result)
        exports.append(json.loads(result))
    return exports


def completed_paths(run, count):
    require(not (run / "exited-at.txt").exists(), "Use this capture before the campaign teardown")
    log = direct_file(run / "campaign.log").read_text()
    marker = re.search(rf"^per-test coverage \[([1-9]\d*)/{count}\] ", log, re.MULTILINE)
    require(marker is not None and int(marker[1]) <= count, "The completed baseline has no coverage progress receipt")
    retained = run / "Navigation" / ".mutantkit" / "sandboxes"
    candidates = list(retained.glob("sbx_*/.mutantkit/Results/baseline.xcresult"))
    require(len(candidates) == 1, "Expected one retained baseline result")
    bundle = candidates[0]
    products = bundle.parents[1] / "DerivedData" / "Build" / "Products"
    test_runs = list(products.glob("NavigationStudy_iphonesimulator*-arm64.xctestrun"))
    require(len(test_runs) == 1, "Expected one native ARM64 baseline xctestrun")
    return bundle, [direct_file(test_runs[0]), *(direct_file(products / "Debug-iphonesimulator" / path)
                                                 for path in BINARIES)]


def capture(run, output):
    require(run.is_dir() and run == run.resolve(strict=True), "Use a direct campaign directory")
    require(output.parent.is_dir() and output.parent == output.parent.resolve(strict=True)
            and not output.exists() and not output.is_symlink()
            and not output.is_relative_to(run / "Navigation"), "Use a new output directory outside the build tree")
    expected = declared_methods(run)
    bundle, products = completed_paths(run, len(expected))
    before = bundle_files(bundle)
    product_digests = {str(item.relative_to(run)): digest(item) for item in products}
    campaign_files = ("plan.json", "mutantkit.yml", "native-source.tar", "declared-debug-tests.txt")
    inputs = {name: digest(direct_file(run / name)) for name in campaign_files}
    config = (run / "mutantkit.yml").read_text()
    require("\n  retestKilledMutants: true\n" in config, "Expected the resolved confirmation configuration")
    plan = json.loads((run / "plan.json").read_text())
    with tempfile.TemporaryDirectory(prefix="baseline-capture.", dir=output.parent) as staging:
        snapshot = Path(staging) / "retained"
        snapshot.mkdir()
        copied = snapshot / bundle.name
        shutil.copytree(bundle, copied, symlinks=True)
        require(before == bundle_files(copied) == bundle_files(bundle), "Baseline result changed during capture")
        for source in products:
            relative = str(source.relative_to(run))
            destination = snapshot / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
            require(product_digests[relative] == digest(destination) == digest(direct_file(source)),
                    "Baseline product changed during capture")
        summary, tests = export_tests(copied, snapshot)
        methods = verify_roster(summary, tests, expected)
        receipt = {
            "plan_id": plan["planID"],
            "configuration_hash": plan["configurationHash"],
            "input_sha256": inputs,
            "original_xcresult_path": str(bundle.relative_to(run)),
            "bundle_file_sha256": before,
            "original_product_paths_sha256": product_digests,
            "export_sha256": {f"{kind}.json": digest(snapshot / f"{kind}.json") for kind in ("summary", "tests")},
            "passed_method_ids": methods,
            "campaign_result_binding_pending": True,
        }
        (snapshot / "capture.json").write_text(json.dumps(receipt, indent=2) + "\n")
        output.mkdir()
        try:
            snapshot.rename(output / "baseline")
        except OSError:
            output.rmdir()
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    try:
        require(not args.run.is_symlink(), "The campaign directory cannot be a symlink")
        run = args.run.resolve(strict=True)
        output = args.output.parent.resolve(strict=True) / args.output.name
        capture(run, output)
    except (KeyError, OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
