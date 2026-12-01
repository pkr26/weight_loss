"""Bind a native baseline capture to the successful terminal engine commands."""

import argparse
import json
from pathlib import Path
import runpy
import subprocess
import tarfile
import tempfile


AREA = Path(__file__).resolve().parent.parent
INPUT_FILES = (
    "plan.json", "mutantkit.yml", "native-source.tar", "declared-debug-tests.txt", "runtime.json",
    "seed-device.txt", "repository.txt", "revision.txt", "source-tree.txt",
)


def command_matches(command, workspace, action, options, require):
    arguments = command["arguments"]
    require(isinstance(arguments, list) and all(isinstance(item, str) for item in arguments)
            and arguments.count(action) == 1 and command["exitCode"] == 0
            and command["workingDirectory"] == str(workspace) and command["executable"] == "/usr/bin/xcodebuild",
            f"Unexpected completed {action} command")
    for flag, expected in options.items():
        require(arguments.count(flag) == 1 and arguments[arguments.index(flag) + 1:][:1] == [str(expected)],
                f"The completed {action} command differs at {flag}")


def bind(run, source_archive):
    terminal_tools = AREA / "P0-05-native-current-preflight" / "terminal-tools"
    terminal_api = runpy.run_path(terminal_tools / "native_terminal_inputs.py")
    capture_api = runpy.run_path(AREA / "P0-05-native-confirmed-campaign" / "capture-baseline.py")
    product_api = runpy.run_path(AREA / "P0-05-native-product-digest" / "replay-product-digest.py")
    require, digest, tree_files = (capture_api[key] for key in ("require", "digest", "tree_files"))
    read = terminal_api["read_json"]
    require(run.is_dir() and run == run.resolve(strict=True), "Use the direct terminal campaign directory")
    terminal = terminal_api["open_terminal_run"](run)
    root = terminal.root
    require(terminal.exit_code == terminal.cleanup_exit == 0
            and terminal.manifest["policy"]["retestKilledMutants"] is True,
            "Expected a successful terminal run with assertion confirmations enabled")
    plan = read(root / "plan.json")
    result_path = root / "results.json"
    manifest_path = terminal.archive / "manifest.json"
    report_digest, manifest_digest = digest(result_path), digest(manifest_path)
    require(read(result_path) == terminal.report and read(manifest_path) == terminal.manifest,
            "The terminal engine report or manifest changed")
    capture = root / "baseline-retained" / "baseline"
    capture_file = capture / "capture.json"
    snapshot = read(capture_file)
    capture_digest = digest(capture_file)
    inputs = {name: digest(terminal_api["exact_path"](root / name)) for name in INPUT_FILES}
    project = str(root / "Navigation")
    require(snapshot["input_sha256"] == inputs and snapshot["plan_id"] == plan["planID"] == terminal.report["planID"]
            and plan["projectRoot"] == terminal.report["projectRoot"] == project
            and snapshot["configuration_hash"] == plan["configurationHash"],
            "The captured inputs differ from the terminal plan and launcher")
    require(all(terminal.report["toolchain"].get(key) == value for key, value in plan["toolchain"].items()),
            "The terminal toolchain differs from the plan")

    workspace = root / "Navigation" / ".mutantkit" / "sandboxes" / capture_api["BASELINE_SANDBOX"]
    derived_data = workspace / ".mutantkit" / "DerivedData"
    xctestrun = derived_data / "Build" / "Products" / capture_api["XCTESTRUN"]
    original_result = workspace / ".mutantkit" / "Results" / "baseline.xcresult"
    clean_products = workspace.parent / capture_api["CLEAN_PRODUCTS"]
    require(snapshot["original_workspace_path"] == str(workspace)
            and snapshot["original_xcresult_path"] == str(original_result.relative_to(root))
            and snapshot["original_xctestrun_path"] == str(xctestrun.relative_to(root))
            and snapshot["clean_products_clone_path"] == str(clean_products.relative_to(root)),
            "The captured paths differ from the pinned baseline sandbox")
    baseline = terminal.report["baseline"]
    expected_methods = capture_api["declared_methods"](root)
    counts = baseline["testSummary"]
    require(baseline["passed"] is True and counts["total"] == counts["passed"] == len(expected_methods)
            and counts["failed"] == 0 and counts["failingTests"] == [], "The terminal engine baseline did not pass")
    seed = (root / "seed-device.txt").read_text().strip()
    destination = f"platform=iOS Simulator,id={seed}"
    command_matches(baseline["buildCommand"], workspace, "build-for-testing",
                    {"-project": workspace / "NavigationStudy.xcodeproj", "-scheme": "NavigationStudy",
                     "-destination": destination, "-derivedDataPath": derived_data}, require)
    test = baseline["testCommand"]
    command_matches(test, workspace, "test-without-building",
                    {"-xctestrun": xctestrun, "-resultBundlePath": original_result, "-destination": destination}, require)
    selected = [item for item in test["arguments"] if item.startswith(("-only-testing", "-skip-testing"))]
    require(selected == ["-only-testing:NavigationStudyUITests"], "The terminal baseline did not select the full target")

    raw_bundle = capture / "baseline.xcresult"
    result_tree = tree_files(raw_bundle)
    require(result_tree == snapshot["bundle_file_sha256"], "The retained baseline result files differ")
    with tempfile.TemporaryDirectory(prefix="native-terminal-baseline.") as directory:
        scratch = Path(directory).resolve()
        git, revision = capture_api["frozen_git"](root)
        _, source_hashes = capture_api["verify_frozen_source"](root, scratch, expected_methods, git, revision)
        require(source_hashes == snapshot["detached_source_files_sha256"], "The frozen source differs from the capture")
        summary, tests = capture_api["export_tests"](raw_bundle, scratch)
        exports = {name: digest(scratch / name) for name in ("summary.json", "tests.json")}
        require(exports == snapshot["export_sha256"]
                and all(digest(terminal_api["exact_path"](capture / name)) == value for name, value in exports.items()),
                "The copied XCTest exports differ from the raw result")
    methods = capture_api["verify_roster"](summary, tests, expected_methods)
    device = capture_api["verify_destination"](summary, root, read(root / "runtime.json"))
    require(methods == snapshot["passed_method_ids"] and device == snapshot["device"], "The replayed result differs")
    start, finish = (terminal_api["moment"](terminal.report[key]).timestamp() for key in ("startedAt", "finishedAt"))
    require(start <= summary["startTime"] <= summary["finishTime"] <= finish,
            "The captured XCTest result is outside the terminal execution window")
    comparison = product_api["replay"](capture, source_archive, baseline["buildProductHash"])
    require(comparison["matched_expected_digest"] is True, "The clean product digest differs from the engine baseline")
    require(capture_digest == comparison["capture_sha256"] == digest(capture_file)
            and tree_files(raw_bundle) == result_tree
            and inputs == {name: digest(terminal_api["exact_path"](root / name)) for name in INPUT_FILES}
            and report_digest == digest(result_path) and manifest_digest == digest(manifest_path),
            "The retained baseline or terminal inputs changed during verification")
    return {
        "plan_id": plan["planID"],
        "run_id": terminal.manifest["runID"],
        "configuration_hash": plan["configurationHash"],
        "terminal_report_sha256": report_digest,
        "sealed_manifest_sha256": manifest_digest,
        "capture_sha256": capture_digest,
        "product_digest": comparison["replayed_product_digest"],
        "original_workspace": str(workspace),
        "passed_method_ids": methods,
        "baseline_bound": True,
        "admitted_mutant_outcomes": 0,
        "phase_score": None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", required=True, type=Path)
    parser.add_argument("--source-archive", required=True, type=Path)
    args = parser.parse_args()
    try:
        report = bind(args.run.absolute(), args.source_archive.absolute())
    except (KeyError, OSError, RuntimeError, TypeError, ValueError, subprocess.SubprocessError, tarfile.TarError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
