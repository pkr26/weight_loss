"""Retain completed baseline evidence before the confirmed campaign removes its sandbox."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile


BINARIES = (
    "NavigationStudy.app/NavigationStudy",
    "NavigationStudy.app/NavigationStudy.debug.dylib",
    "NavigationStudyUITests-Runner.app/NavigationStudyUITests-Runner",
    "NavigationStudyUITests-Runner.app/PlugIns/NavigationStudyUITests.xctest/NavigationStudyUITests",
)
TARGET_PREFIX = "NavigationStudyUITests/"
TEST_URL_PREFIX = "test://com.apple.xcode/NavigationStudy/"
XCTESTRUN = "NavigationStudy_iphonesimulator27.2-arm64.xctestrun"
BASELINE_SANDBOX = "sbx_" + hashlib.sha256(b"baseline").hexdigest()[:20]
CLEAN_PRODUCTS = "prd_" + hashlib.sha256(b"baseline-control").hexdigest()[:20]
MUTANTKIT_SHA256 = "b838653c3eb201e012127d945a236dddfd991c6f034eab69aca792d77ba08be3"
CONFIRMATION_TEMPLATE_SHA256 = "139a6e58367ea096a62530a12af473381849472a02236afda225f32e911756ea"
SEED_TOKEN = b"__P0_SIMULATOR_UDID__"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest_stream(stream):
    result = hashlib.sha256()
    for block in iter(lambda: stream.read(1024 * 1024), b""):
        result.update(block)
    return result.hexdigest()


def digest(path):
    with path.open("rb") as stream:
        return digest_stream(stream)


def direct_file(path):
    require(path.is_file() and path == path.resolve(strict=True), f"Expected regular file: {path}")
    return path


def tree_files(root):
    require(root.is_dir() and root == root.resolve(strict=True), f"Expected direct evidence directory: {root}")
    files = {}
    for path in sorted(root.rglob("*")):
        require(not path.is_symlink(), f"Unexpected link in evidence: {path}")
        if not path.is_dir():
            files[str(path.relative_to(root))] = digest(direct_file(path))
    require(bool(files), f"The evidence directory is empty: {root}")
    return files


def retain_tree(source, destination):
    before = tree_files(source)
    shutil.copytree(source, destination, symlinks=True)
    require(before == tree_files(destination) == tree_files(source), f"Evidence changed during capture: {source}")
    return before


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


def verify_destination(summary, run, runtime):
    devices = summary["devicesAndConfigurations"]
    require(len(devices) == 1, "Expected one baseline simulator destination")
    device = devices[0]["device"]
    seed = direct_file(run / "seed-device.txt").read_text().strip()
    require(runtime["identifier"] == "com.apple.CoreSimulator.SimRuntime.iOS-27-2"
            and runtime["version"] == device["osVersion"] == "27.2"
            and runtime["buildversion"] == device["osBuildNumber"] == "24B8117"
            and runtime["isAvailable"] is True
            and device["deviceId"].casefold() == seed.casefold()
            and device["modelName"] == "iPhone 17e"
            and device["architecture"] == "arm64" and device["platform"] == "iOS Simulator",
            "The baseline destination differs from the pinned seed and runtime")
    return device


def export_tests(bundle, folder):
    exports = []
    for kind in ("summary", "tests"):
        command = ["xcrun", "xcresulttool", "get", "test-results", kind, "--path", str(bundle)]
        result = subprocess.check_output(command, timeout=45)
        (folder / f"{kind}.json").write_bytes(result)
        exports.append(json.loads(result))
    return exports


def completed_paths(run, count):
    terminal = [run / name for name in ("results.json", "exit.txt", "exited-at.txt", "cleanup-exit.txt")]
    require(not any(path.exists() or path.is_symlink() for path in terminal),
            "Use this capture before the campaign teardown")
    log = direct_file(run / "campaign.log").read_text()
    marker = re.search(rf"^per-test coverage \[([1-9]\d*)/{count}\] ", log, re.MULTILINE)
    require(marker is not None and int(marker[1]) <= count, "The completed baseline has no coverage progress receipt")
    retained = run / "Navigation" / ".mutantkit" / "sandboxes"
    workspace = retained / BASELINE_SANDBOX
    baseline = workspace / ".mutantkit" / "Results" / "baseline.xcresult"
    original_xctestrun = workspace / ".mutantkit" / "DerivedData" / "Build" / "Products" / XCTESTRUN
    direct_file(original_xctestrun)
    products = retained / CLEAN_PRODUCTS
    direct_file(products / XCTESTRUN)
    for path in BINARIES:
        direct_file(products / "Debug-iphonesimulator" / path)
    return workspace, baseline, original_xctestrun, products


def archive_hashes(path):
    files = {}
    with tarfile.open(path, "r:") as archive:
        for member in archive:
            if member.isdir():
                continue
            require(member.isfile() and member.name not in files, "The frozen archive has an unexpected source member")
            with archive.extractfile(member) as stream:
                files[member.name] = digest_stream(stream)
    return files


def frozen_git(run):
    repository = Path((run / "repository.txt").read_text().strip())
    revision = (run / "revision.txt").read_text().strip()
    require(repository.is_absolute() and repository == repository.resolve(strict=True)
            and re.fullmatch(r"[0-9a-f]{40}", revision), "Expected an exact Git repository and revision")
    git = ["git", "--no-replace-objects", "-C", str(repository)]
    object_type = subprocess.check_output(git + ["cat-file", "-t", revision], text=True, timeout=15).strip()
    require(object_type == "commit", "The recorded Git revision must identify a commit")
    return git, revision


def verify_frozen_source(run, staging, expected_methods, git, revision):
    sources = list(run.glob("verified-source.*"))
    require(len(sources) == 1, "Expected one detached source comparison from the launcher")
    source = sources[0]
    source_hashes = tree_files(source)
    require(archive_hashes(run / "native-source.tar") == source_hashes, "The detached source differs from the frozen archive")
    tree_ref = f"{revision}:Prototypes/Navigation"
    tree = subprocess.check_output(git + ["rev-parse", tree_ref], text=True, timeout=15).strip()
    require(tree == (run / "source-tree.txt").read_text().strip(), "The recorded native tree differs from Git")
    reproduction = staging / "replayed-source.tar"
    with reproduction.open("wb") as stream:
        subprocess.run(git + ["archive", tree_ref], stdout=stream, check=True, timeout=15)
    require(archive_hashes(reproduction) == source_hashes, "The frozen archive differs from the recorded Git revision")
    test_source = (source / "NativeUITests" / "NavigationStudyUITests.swift").read_text()
    names = re.findall(r"^[ \t]*func (test\w+)\(\)", test_source, re.MULTILINE | re.ASCII)
    methods = {TARGET_PREFIX + TARGET_PREFIX + name for name in names}
    require(len(names) == len(expected_methods) and methods == expected_methods,
            "The declared method roster differs from the frozen XCTest source")
    return source, source_hashes


def verify_plan(run, original, mutantkit, staging, source):
    require(digest(direct_file(mutantkit)) == MUTANTKIT_SHA256, "Expected the pinned MutantKit executable")
    path = staging / "replayed-plan.json"
    subprocess.check_output(
        [str(mutantkit), "plan", "--project-root", str(source),
         "--config", str(run / "mutantkit.yml"), "--output", str(path)], timeout=30,
    )
    replay = json.loads(path.read_text())
    omitted = {"createdAt", "projectRoot"}
    frozen = {key: value for key, value in original.items() if key not in omitted}
    reproduced = {key: value for key, value in replay.items() if key not in omitted}
    require(frozen == reproduced and not original["skipped"], "The frozen plan differs from the full configuration replay")


def capture(run, output, mutantkit):
    require(run.is_dir() and run == run.resolve(strict=True), "Use a direct campaign directory")
    require(output.parent.is_dir() and output.parent == output.parent.resolve(strict=True)
            and not output.exists() and not output.is_symlink()
            and not output.is_relative_to(run / "Navigation"), "Use a new output directory outside the build tree")
    expected = declared_methods(run)
    workspace, bundle, origin_xctestrun, products = completed_paths(run, len(expected))
    campaign_files = ("plan.json", "mutantkit.yml", "native-source.tar", "declared-debug-tests.txt",
                      "runtime.json", "seed-device.txt", "repository.txt", "revision.txt", "source-tree.txt")
    inputs = {name: digest(direct_file(run / name)) for name in campaign_files}
    seed = (run / "seed-device.txt").read_bytes().strip()
    require(re.fullmatch(rb"[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}", seed),
            "Expected a simulator seed UUID")
    git, revision = frozen_git(run)
    template = subprocess.check_output(git + ["show", f"{revision}:config/mutation-plan.P0-native.yml"], timeout=15)
    require(hashlib.sha256(template).hexdigest() == CONFIRMATION_TEMPLATE_SHA256,
            "The recorded Git revision lacks the pinned confirmation template")
    pin_bytes = subprocess.check_output(git + ["show", f"{revision}:config/swift-mutation-tool.json"], timeout=15)
    require(json.loads(pin_bytes)["binary_sha256"] == MUTANTKIT_SHA256,
            "The recorded Git revision differs from the pinned MutantKit executable")
    resolved = template.replace(SEED_TOKEN, seed)
    require(template.count(SEED_TOKEN) == 1 and (run / "mutantkit.yml").read_bytes() == resolved,
            "The configuration differs from the reviewed confirmation template and seed")
    plan = json.loads((run / "plan.json").read_text())
    runtime = json.loads((run / "runtime.json").read_text())
    with tempfile.TemporaryDirectory(prefix="baseline-capture.", dir=output.parent) as staging:
        staging = Path(staging)
        source, source_hashes = verify_frozen_source(run, staging, expected, git, revision)
        verify_plan(run, plan, mutantkit, staging, source)
        snapshot = staging / "retained"
        snapshot.mkdir()
        copied = snapshot / bundle.name
        bundle_digests = retain_tree(bundle, copied)
        product_digests = retain_tree(products, snapshot / "clean-products")
        summary, tests = export_tests(copied, snapshot)
        methods = verify_roster(summary, tests, expected)
        device = verify_destination(summary, run, runtime)
        require(inputs == {name: digest(direct_file(run / name)) for name in campaign_files},
                "Campaign inputs changed during capture")
        require(tree_files(source) == source_hashes, "The detached source changed during capture")
        completed_paths(run, len(expected))
        receipt = {
            "plan_id": plan["planID"],
            "configuration_hash": plan["configurationHash"],
            "configuration_template_sha256": CONFIRMATION_TEMPLATE_SHA256,
            "mutantkit_sha256": MUTANTKIT_SHA256,
            "input_sha256": inputs,
            "detached_source_files_sha256": source_hashes,
            "original_workspace_path": str(workspace),
            "original_xcresult_path": str(bundle.relative_to(run)),
            "original_xctestrun_path": str(origin_xctestrun.relative_to(run)),
            "clean_products_clone_path": str(products.relative_to(run)),
            "clean_product_files_sha256": product_digests,
            "bundle_file_sha256": bundle_digests,
            "export_sha256": {f"{kind}.json": digest(snapshot / f"{kind}.json") for kind in ("summary", "tests")},
            "passed_method_ids": methods,
            "device": device,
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
    parser.add_argument("--mutantkit", required=True, type=Path)
    args = parser.parse_args()
    try:
        capture(args.run.absolute(), args.output.absolute(), args.mutantkit.absolute())
    except (KeyError, OSError, RuntimeError, ValueError, subprocess.SubprocessError, tarfile.TarError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
