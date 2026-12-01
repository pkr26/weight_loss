"""Bind a native baseline capture to the successful terminal engine commands."""

import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import runpy
import subprocess
import tarfile
import tempfile


AREA = Path(__file__).resolve().parent.parent
INPUT_FILES = (
    "plan.json", "mutantkit.yml", "native-source.tar", "declared-debug-tests.txt", "runtime.json",
    "seed-device.txt", "repository.txt", "revision.txt", "source-tree.txt",
)


def command_matches(command, workspace, action, arguments, require):
    require(command["arguments"] == [str(item) for item in arguments]
            and type(command["exitCode"]) is int and command["exitCode"] == 0
            and command["workingDirectory"] == str(workspace) and command["executable"] == "/usr/bin/xcodebuild"
            and command["environmentOverrides"] == {},
            f"Unexpected completed {action} command")


def bind(run, source_archive, mutantkit):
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
    toolchain = terminal.report["toolchain"]
    require(all(toolchain.get(key) == value for key, value in plan["toolchain"].items())
            and toolchain["buildSDKIdentity"] == "sdk:iphonesimulator:27.2(24B8118)"
            and toolchain["destinationRuntimeIdentity"] == "simulator:com.apple.CoreSimulator.SimRuntime.iOS-27-2",
            "The terminal toolchain differs from the plan")
    xcode_receipt = terminal_api["exact_path"](root / "xcode-version.txt")
    require(xcode_receipt.read_text() == product_api["XCODE_VERSION"], "The launcher Xcode build differs")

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
    require(baseline["passed"] is True and all(type(counts[key]) is int for key in ("total", "passed", "failed"))
            and counts["total"] == counts["passed"] == len(expected_methods)
            and counts["failed"] == 0 and counts["failingTests"] == [], "The terminal engine baseline did not pass")
    seed = (root / "seed-device.txt").read_text().strip()
    destination = f"platform=iOS Simulator,id={seed}"
    work_unit = terminal.manifest["workUnitID"]
    require(isinstance(work_unit, str) and re.fullmatch(r"[0-9a-f]{16}", work_unit), "Invalid sealed work unit")
    run_manifest_path = root / "Navigation" / ".mutantkit" / f"run-manifest-{work_unit}.json"
    run_manifest = read(run_manifest_path)
    run_manifest_digest = digest(run_manifest_path)
    resolved = run_manifest["resolvedDestination"]
    require(run_manifest["workUnitID"] == work_unit and run_manifest["planID"] == plan["planID"]
            and run_manifest["configurationHash"] == plan["configurationHash"]
            and run_manifest["toolchain"] == toolchain and run_manifest["scheme"] == "NavigationStudy"
            and run_manifest["testTargets"] == ["NavigationStudyUITests"] and run_manifest["extraTestArguments"] == []
            and resolved["requested"] == destination and resolved["device"]["udid"] == seed
            and resolved["device"]["runtimeIdentifier"] == "com.apple.CoreSimulator.SimRuntime.iOS-27-2",
            "The engine run manifest differs from the resolved baseline inputs")
    command_matches(baseline["buildCommand"], workspace, "build-for-testing",
                    ["-project", workspace / "NavigationStudy.xcodeproj", "build-for-testing", "-scheme",
                     "NavigationStudy", "-destination", destination, "-derivedDataPath", derived_data], require)
    test = baseline["testCommand"]
    command_matches(test, workspace, "test-without-building",
                    ["test-without-building", "-xctestrun", xctestrun, "-destination", destination,
                     "-resultBundlePath", original_result, "-collect-test-diagnostics", "never",
                     "-enableCodeCoverage", "YES", "-only-testing:NavigationStudyUITests"], require)

    raw_bundle = capture / "baseline.xcresult"
    result_tree = tree_files(raw_bundle)
    require(result_tree == snapshot["bundle_file_sha256"], "The retained baseline result files differ")
    with tempfile.TemporaryDirectory(prefix="native-terminal-baseline.") as directory:
        scratch = Path(directory).resolve()
        git, revision = capture_api["frozen_git"](root)
        template = subprocess.check_output(git + ["show", f"{revision}:config/mutation-plan.P0-native.yml"], timeout=15)
        template_pin = capture_api["CONFIRMATION_TEMPLATE_SHA256"]
        require(hashlib.sha256(template).hexdigest() == snapshot["configuration_template_sha256"] == template_pin
                and template.replace(capture_api["SEED_TOKEN"], seed.encode()) == (root / "mutantkit.yml").read_bytes(),
                "The terminal configuration differs from the reviewed confirmation template")
        source, source_hashes = capture_api["verify_frozen_source"](root, scratch, expected_methods, git, revision)
        require(source_hashes == snapshot["detached_source_files_sha256"], "The frozen source differs from the capture")
        capture_api["verify_plan"](root, plan, mutantkit, scratch, source)
        summary, tests = capture_api["export_tests"](raw_bundle, scratch)
        exports = {name: digest(scratch / name) for name in ("summary.json", "tests.json")}
        require(exports == snapshot["export_sha256"]
                and all(digest(terminal_api["exact_path"](capture / name)) == value for name, value in exports.items()),
                "The copied XCTest exports differ from the raw result")
    methods = capture_api["verify_roster"](summary, tests, expected_methods)
    device = capture_api["verify_destination"](summary, root, read(root / "runtime.json"))
    require(methods == snapshot["passed_method_ids"] and device == snapshot["device"], "The replayed result differs")
    start, finish = (
        datetime.fromisoformat(terminal.report[key].replace("Z", "+00:00")).timestamp()
        for key in ("startedAt", "finishedAt")
    )
    require(start <= summary["startTime"] <= summary["finishTime"] <= finish,
            "The captured XCTest result is outside the terminal execution window")
    comparison = product_api["replay"](capture, source_archive, baseline["buildProductHash"])
    require(comparison["matched_expected_digest"] is True, "The clean product digest differs from the engine baseline")
    require(capture_digest == comparison["capture_sha256"] == digest(capture_file)
            and tree_files(raw_bundle) == result_tree
            and inputs == {name: digest(terminal_api["exact_path"](root / name)) for name in INPUT_FILES}
            and report_digest == digest(result_path) and manifest_digest == digest(manifest_path)
            and run_manifest_digest == digest(run_manifest_path)
            and xcode_receipt.read_text() == product_api["XCODE_VERSION"],
            "The retained baseline or terminal inputs changed during verification")
    return {
        "plan_id": plan["planID"],
        "run_id": terminal.manifest["runID"],
        "configuration_hash": plan["configurationHash"],
        "terminal_report_sha256": report_digest,
        "sealed_manifest_sha256": manifest_digest,
        "engine_run_manifest_sha256": run_manifest_digest,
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
    parser.add_argument("--mutantkit", required=True, type=Path)
    args = parser.parse_args()
    try:
        report = bind(args.run.absolute(), args.source_archive.absolute(), args.mutantkit.absolute())
    except (KeyError, OSError, RuntimeError, TypeError, ValueError, subprocess.SubprocessError, tarfile.TarError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
