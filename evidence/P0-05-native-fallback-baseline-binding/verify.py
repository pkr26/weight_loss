"""Bind a closed full-suite fallback's retained XCTest and clean products."""

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile


AREA = Path(__file__).resolve().parents[1]
FALLBACK = "P0-05-native-full-suite-fallback"
TERMINAL = "P0-05-native-current-preflight/terminal-tools/native_terminal_inputs.py"
ORIGINAL = "P0-05-native-baseline-binding/bind-terminal-baseline.py"
PRODUCT = "P0-05-native-product-digest/replay-product-digest.py"
PINS = {
    f"{FALLBACK}/runtime.py": "b0dde220bd7d720e48a2a71c73fbe1aca8a533833e61b88db9436c47004cfaa5",
    f"{FALLBACK}/launch.sh": "1e73f161a30161fbcd18b81935ebf8bb01be7f51810f52913acd95a345921a1c",
    TERMINAL: "4ebd93b40608ef12eeafd1ea64d915043b0e8e66d25dec45bfba9ba36f80ff0a",
    ORIGINAL: "b8bf2c28c681fe2f45ecefc08e11e8f810ccf20ee88e843b53f04dca49c3db71",
    PRODUCT: "23532bd811e69f5d45b284ddc78e13a05dfb11fd61c00168bb7bdad0be800492",
    "P0-05-native-product-digest/main.swift": "a37b88d20de9016702b5275bb48cdf68a28a609e496dfd4bbab758b54c4843e7",
}
CAPTURE_INPUTS = (
    "selection.json", "full-plan.json", "fallback-plan.json", "plan.json", "native-source.tar",
    "mutantkit.yml", "runtime.json", "declared-debug-tests.txt", "seed-device.txt",
    "source-tree.txt", "revision.txt", "repository.txt",
)
EXECUTION_INPUTS = (
    "exit.txt", "cleanup-exit.txt", "started-at.txt", "exited-at.txt", "wrapper-pid.txt",
    "engine-pid.txt", "baseline-capture-status.json", "remaining-seed-or-clones.json",
    "campaign.log", "xcode-version.txt", "results.json", "runtime.py", "launch.sh", "launch-ready.json",
)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def reviewed(path, *, source=False):
    file = AREA / path
    require(file.is_file() and file.resolve(strict=True) == file, f"Expected a direct reviewed input {path}")
    raw = file.read_bytes()
    require(sha256(raw).hexdigest() == PINS[path], f"Changed reviewed input {path}")
    if source:
        return raw
    namespace = {"__name__": "p0_fallback_binding", "__file__": str(file)}
    exec(compile(raw, str(file), "exec"), namespace)
    return namespace


def hash_files(run, names, capture):
    return {name: capture["digest"](capture["direct_file"](run / name)) for name in names}


def read_record(path, planner):
    return planner["json_record"](planner["read"](path))


def require_wrapper_closed(root, terminal):
    for name in ("exit.txt", "cleanup-exit.txt"):
        terminal["exact_path"](root / name)
    launcher = str(root / "launch.sh")
    commands = subprocess.check_output(["/bin/ps", "-ww", "-Ao", "pid=,command="], text=True, timeout=10)
    script = re.compile(r"(?<!\S)" + re.escape(launcher) + r"(?=\s|$)")
    for line in commands.splitlines():
        fields = line.split(maxsplit=2)
        if len(fields) < 2:
            continue
        is_wrapper = (len(fields) == 3 and Path(fields[1]).name in {"bash", "sh", "zsh"}
                      and script.search(fields[2]) is not None)
        require(fields[1] != launcher and not is_wrapper, "The fallback wrapper is still active")


def verify_launcher(root, selection, planner, before, product):
    ready = read_record(root / "launch-ready.json", planner)
    seed = ready["seed"]
    require(before["runtime.py"] == PINS[f"{FALLBACK}/runtime.py"] and before["launch.sh"] == PINS[f"{FALLBACK}/launch.sh"]
            and json.loads(planner["read"](root / "remaining-seed-or-clones.json")) == []
            and planner["read"](root / "xcode-version.txt").decode() == product["XCODE_VERSION"]
            and ready["state"] == "launch_inputs_verified" and ready["plan_id"] == selection["plan_id"]
            and ready["work_unit_id"] == selection["work_unit_id"] and ready["ordered_ids"] == selection["ordered_ids"]
            and type(ready["checked_methods"]) is int and ready["checked_methods"] == 29
            and seed["udid"] == selection["seed"] and seed["state"] == "Booted" and seed["isAvailable"] is True
            and seed["name"] == "P0 Full Suite Fallback " + root.name.rsplit(".", 1)[-1]
            and seed["deviceTypeIdentifier"] == "com.apple.CoreSimulator.SimDeviceType.iPhone-17e",
            "The fallback wrapper, launch readiness, cleanup or toolchain evidence differs")


def verify_capture_status(root, selection, planner):
    status = read_record(root / "baseline-capture-status.json", planner)
    attempts = status["attempts"]
    require(status == {"state": "baseline_capture_retained", "attempts": attempts, "engine_exit": 0}
            and type(status["engine_exit"]) is int and type(attempts) is int and attempts >= 1,
            "The fallback capture has no successful wrapper receipt")
    successful = read_record(root / f"baseline-capture-{attempts}.json", planner)
    require(successful == {"passed_method_count": 29, "plan_id": selection["plan_id"],
                            "state": status["state"], "work_unit_id": selection["work_unit_id"]}
            and type(successful["passed_method_count"]) is int
            and planner["read"](root / f"baseline-capture-{attempts}.stderr") == b"",
            "The retained baseline lacks its exact capture attempt receipt")
    return attempts


def verify_progress(root, snapshot, planner, runtime):
    log = planner["read"](root / "campaign.log")
    pid = planner["read"](root / "engine-pid.txt").decode("ascii").strip()
    require(re.fullmatch(r"[1-9][0-9]{0,8}", pid), "Fallback engine PID differs")
    match = runtime["PROGRESS"].search(log)
    require(match is not None and tuple(int(value or b"0") for value in match.groups()[:2]) == (1, 13)
            and sum(int(value or b"0") for value in match.groups()[2:]) == 1,
            "The terminal log lacks valid first-candidate progress")
    prefix = log[:match.end()]
    require(len(re.findall(rb"^mutants \[", prefix, re.MULTILINE)) == 1,
            "Unexpected earlier candidate progress in the retained prefix")
    record = snapshot["progress_receipt"]
    expected = {"engine_pid": int(pid), "completed_candidates_at_marker": 1,
                "log_prefix_bytes": len(prefix), "log_prefix_sha256": sha256(prefix).hexdigest(),
                "line": match[0].decode().rstrip("\n")}
    require(record == expected and all(type(record[key]) is int for key in
                                       ("engine_pid", "completed_candidates_at_marker", "log_prefix_bytes")),
            "The retained baseline progress receipt differs from the terminal log")


def verify_run_scope(terminal, plan, selection, toolchain, planner):
    report, seal = terminal.report, terminal.manifest
    identifiers = selection["ordered_ids"]
    plan_id = plan["planID"]
    unit = sha256("\x1f".join([plan_id, *identifiers]).encode("ascii")).hexdigest()[:16]
    points = {item["id"]: item for item in plan["mutations"]}
    require(plan["projectRoot"] == report["projectRoot"] == str(terminal.root / "Navigation")
            and report["planID"] == seal["planID"] == selection["plan_id"] == plan_id
            and seal["workUnitID"] == selection["work_unit_id"] == unit
            and [row["id"] for row in plan["mutations"]] == identifiers
            and len(set(identifiers)) == len(seal["entries"]) == len(report["results"]) == 8
            and {row["mutationID"] for row in seal["entries"]} == set(identifiers)
            and {row["mutationRef"]["mutationID"] for row in report["results"]} == set(identifiers)
            and all(row["mutationRef"]["planID"] == plan_id and row["mutationRef"]["workUnitID"] == unit
                    and row["point"] == points[row["mutationRef"]["mutationID"]] for row in report["results"])
            and seal["policy"] == {"confirmCrashKills": True, "confirmTimedOutMutants": True, "retestKilledMutants": True}
            and all(value is True for value in seal["policy"].values()),
            "The terminal work unit, candidate inventory or confirmation policy differs")
    require(all(toolchain.get(key) == value for key, value in plan["toolchain"].items())
            and toolchain["buildSDKIdentity"] == "sdk:iphonesimulator:27.2(24B8118)"
            and toolchain["destinationRuntimeIdentity"] == "simulator:com.apple.CoreSimulator.SimRuntime.iOS-27-2"
            and read_record(terminal.root / "results.json", planner) == report
            and read_record(terminal.archive / "manifest.json", planner) == seal,
            "The terminal toolchain or report receipts differ from the reviewed plan")
    return unit


def expected_workspace(root, capture):
    sandboxes = root / "Navigation" / ".mutantkit" / "sandboxes"
    workspace = sandboxes / capture["BASELINE_SANDBOX"]
    derived = workspace / ".mutantkit" / "DerivedData"
    result = workspace / ".mutantkit" / "Results" / "baseline.xcresult"
    test_run = derived / "Build" / "Products" / capture["XCTESTRUN"]
    return workspace, derived, result, test_run, sandboxes / capture["CLEAN_PRODUCTS"]


def valid_seconds(value):
    return type(value) in (int, float) and math.isfinite(value) and value > 0


def require_full_commands(root, baseline, snapshot, selection, capture, originals):
    workspace, derived, result, test_run, products = expected_workspace(root, capture)
    require(snapshot["original_workspace_path"] == str(workspace)
            and snapshot["original_xcresult_path"] == str(result.relative_to(root))
            and snapshot["original_xctestrun_path"] == str(test_run.relative_to(root))
            and snapshot["clean_products_clone_path"] == str(products.relative_to(root)),
            "The retained paths differ from the clean fallback workspace")
    target = f"platform=iOS Simulator,id={selection['seed']}"
    build = baseline["buildCommand"]
    test = baseline["testCommand"]
    match = originals["command_matches"]
    match(build, workspace, "build-for-testing",
          ["-project", workspace / "NavigationStudy.xcodeproj", "build-for-testing", "-scheme",
           "NavigationStudy", "-destination", target, "-derivedDataPath", derived], require)
    match(test, workspace, "test-without-building",
          ["test-without-building", "-xctestrun", test_run, "-destination", target,
           "-resultBundlePath", result, "-collect-test-diagnostics", "never"], require)
    require(all(valid_seconds(command["durationSeconds"]) for command in (build, test)),
            "The completed baseline command durations are invalid")
    return target, workspace


def verify_run_manifest(root, report, plan, selection, unit, target, planner, originals):
    file = root / "Navigation" / ".mutantkit" / f"run-manifest-{unit}.json"
    manifest = read_record(file, planner)
    baseline = report["baseline"]
    total, test = baseline["durationSeconds"], baseline["testDurationSeconds"]
    require(valid_seconds(total) and valid_seconds(test) and valid_seconds(baseline["buildDurationSeconds"])
            and baseline["testCommand"]["durationSeconds"] <= test <= total
            and baseline["buildCommand"]["durationSeconds"] <= baseline["buildDurationSeconds"] <= total
            and math.fsum((baseline["buildDurationSeconds"], test)) <= math.nextafter(total, math.inf)
            and baseline.get("profilingDurationSeconds") is None and baseline.get("coverageReused") is None,
            "The retained run does not describe a selector-free baseline without coverage")
    timeout = min(max(total * 3 + 120, 1320), 2400)
    test_timeout = min(max(test * 3 + 120, 1320), 2400)
    seed = selection["seed"]
    name = "P0 Full Suite Fallback " + root.name.rsplit(".", 1)[-1]
    device = {"name": name, "runtimeIdentifier": "com.apple.CoreSimulator.SimRuntime.iOS-27-2",
              "state": "Booted", "udid": seed}
    require(manifest["workUnitID"] == unit and manifest["planID"] == plan["planID"]
            and manifest["configurationHash"] == plan["configurationHash"] and manifest["toolchain"] == report["toolchain"]
            and manifest["scheme"] == "NavigationStudy" and manifest["testTargets"] == manifest["extraTestArguments"] == []
            and manifest["baselineTimeoutSeconds"] == 2400 and manifest["mutantTimeoutSeconds"] == timeout
            and manifest["resolvedDestination"] == {"requested": target, "device": device}
            and manifest["simulatorPreparation"] == {"name": name, "outcome": "alreadyBooted", "udid": seed},
            "The fallback run manifest differs from its exact configuration and seed")
    epoch = originals["epoch"]
    start, finish = (epoch(report[field], require) for field in ("startedAt", "finishedAt"))
    launched, exited = (epoch(planner["read"](root / name).decode().strip(), require)
                        for name in ("started-at.txt", "exited-at.txt"))
    require(launched <= epoch(manifest["resourceSnapshot"]["capturedAt"], require) <= start <= finish
            <= epoch(manifest["startedAt"], require) <= exited and total <= finish - start,
            "The fallback manifest or measured baseline is outside the invocation window")
    return file, manifest, start, finish, test_timeout


def replay_result(folder, staging, snapshot, methods, root, runtime, capture, window, baseline):
    bundle = folder / "baseline.xcresult"
    tree = capture["tree_files"](bundle)
    require(tree == snapshot["bundle_file_sha256"], "The retained XCTest bundle files differ")
    summary, tests = capture["export_tests"](bundle, staging)
    exports = ("summary.json", "tests.json")
    require(hash_files(staging, exports, capture) == snapshot["export_sha256"] == hash_files(folder, exports, capture),
            "The retained XCTest exports differ from the raw result")
    roster = capture["verify_roster"](summary, tests, methods)
    device = capture["verify_destination"](summary, root, runtime)
    start, finish = window
    observed = summary["finishTime"] - summary["startTime"]
    require(roster == snapshot["passed_method_ids"] and device == snapshot["device"]
            and start <= summary["startTime"] < summary["finishTime"] <= finish
            and observed <= baseline["testCommand"]["durationSeconds"] <= baseline["testDurationSeconds"],
            "The raw XCTest roster, simulator or time interval differs")
    return bundle, tree, roster


def replay_products(folder, workspace, staging, snapshot, capture, product, archive, expected):
    require(re.fullmatch(product["HASH_PATTERN"], expected), "The stock product code digest is missing")
    products = folder / "clean-products"
    tree = capture["tree_files"](products)
    require(tree == snapshot["clean_product_files_sha256"] and capture["XCTESTRUN"] in tree
            and all("Debug-iphonesimulator/" + name in tree for name in capture["BINARIES"]),
            "The retained pristine product tree differs or is incomplete")
    source = capture["direct_file"](archive)
    require(capture["digest"](source) == product["SOURCE_ARCHIVE_SHA256"], "MutantKit source archive differs")
    require(product["run"]("/usr/bin/xcodebuild", "-version") == product["XCODE_VERSION"],
            "The product digest replay Xcode version differs")
    reviewed("P0-05-native-product-digest/main.swift", source=True)
    product["stage_sources"](source, staging, require)
    bridge = product["compile_hasher"](staging)
    observed = product["run"](bridge, products, workspace).strip()
    require(observed == expected and capture["digest"](source) == product["SOURCE_ARCHIVE_SHA256"],
            "The pristine product code differs from the terminal baseline")
    return products, tree, observed


def bind(run, archive, kit):
    require(run.is_dir() and run.resolve(strict=True) == run, "Use a direct fallback directory")
    terminal_api = reviewed(TERMINAL)
    # The terminal reader requires both launcher exit receipts before accessing engine files.
    require_wrapper_closed(run, terminal_api)
    terminal = terminal_api["open_terminal_run"](run)
    require(terminal.exit_code == terminal.cleanup_exit == 0, "The fallback did not close with successful cleanup")
    runtime_api = reviewed(f"{FALLBACK}/runtime.py")
    planner, capture, selection, simulator = runtime_api["inputs"](run, AREA, kit)
    originals = reviewed(ORIGINAL)
    product = reviewed(PRODUCT)
    before = hash_files(run, EXECUTION_INPUTS + CAPTURE_INPUTS, capture)
    verify_launcher(run, selection, planner, before, product)
    attempts = verify_capture_status(run, selection, planner)
    attempt_files = (f"baseline-capture-{attempts}.json", f"baseline-capture-{attempts}.stderr")
    attempt_hashes = hash_files(run, attempt_files, capture)
    plan = read_record(run / "plan.json", planner)
    require(before["plan.json"] == selection["fallback_plan_sha256"], "The executed fallback plan differs")
    report = terminal.report
    unit = verify_run_scope(terminal, plan, selection, report["toolchain"], planner)
    planner["verified"](planner["command"](kit, run, "verify", run / "plan.json"), plan, 8)
    folder = run / "baseline-retained" / "baseline"
    file = folder / "capture.json"
    snapshot = read_record(file, planner)
    snapshot_hash = capture["digest"](file)
    require(snapshot["plan_id"] == plan["planID"] and snapshot["work_unit_id"] == unit
            and snapshot["configuration_hash"] == plan["configurationHash"]
            and snapshot["input_sha256"] == {name: before[name] for name in CAPTURE_INPUTS}
            and snapshot["terminal_binding_pending"] is True, "The retained stock capture differs from the executed plan")
    verify_progress(run, snapshot, planner, runtime_api)
    methods = capture["declared_methods"](run)
    require(methods == set(selection["declared_debug_tests"]) and len(methods) == 29,
            "The full Debug method roster differs")
    baseline = report["baseline"]
    counts = baseline["testSummary"]
    require(baseline["passed"] is True and all(type(counts[field]) is int for field in ("total", "passed", "failed"))
            and counts["total"] == counts["passed"] == len(methods) and counts["failed"] == 0 and counts["failingTests"] == [],
            "The terminal full-suite baseline did not pass")
    target, workspace = require_full_commands(run, baseline, snapshot, selection, capture, originals)
    manifest_path, manifest, start, finish, timeout = verify_run_manifest(
        run, report, plan, selection, unit, target, planner, originals
    )
    manifest_files = (manifest_path, terminal.archive / "manifest.json")
    manifest_hashes = [capture["digest"](path) for path in manifest_files]
    with tempfile.TemporaryDirectory(prefix="native-fallback-binding.") as scratch:
        staging = Path(scratch).resolve()
        git, revision = capture["frozen_git"](run)
        _, files = capture["verify_frozen_source"](run, staging, methods, git, revision)
        require(revision == selection["frozen_revision"] and planner["read"](run / "source-tree.txt").decode().strip()
                == selection["frozen_native_tree"] and files == selection["frozen_files"] == snapshot["detached_source_files_sha256"],
                "The retained source differs from the reviewed frozen study")
        bundle, result_tree, roster = replay_result(
            folder, staging, snapshot, methods, run, simulator, capture, (start, finish), baseline
        )
        products, product_tree, digest = replay_products(
            folder, workspace, staging, snapshot, capture, product, archive, baseline["buildProductHash"]
        )
    require(before == hash_files(run, EXECUTION_INPUTS + CAPTURE_INPUTS, capture)
            and attempt_hashes == hash_files(run, attempt_files, capture)
            and manifest_hashes == [capture["digest"](path) for path in manifest_files]
            and snapshot_hash == capture["digest"](capture["direct_file"](file))
            and hash_files(folder, ("summary.json", "tests.json"), capture) == snapshot["export_sha256"]
            and sha256(planner["read"](kit, 128 * 1024 * 1024)).hexdigest() == planner["KIT"]
            and capture["tree_files"](bundle) == result_tree and capture["tree_files"](products) == product_tree,
            "The terminal receipts or baseline artifacts changed during verification")
    return {
        "plan_id": plan["planID"], "work_unit_id": unit, "run_id": terminal.manifest["runID"],
        "frozen_revision": revision, "frozen_native_tree": selection["frozen_native_tree"],
        "configuration_hash": plan["configurationHash"], "terminal_report_sha256": before["results.json"],
        "engine_run_manifest_sha256": manifest_hashes[0], "sealed_manifest_sha256": manifest_hashes[1],
        "capture_sha256": snapshot_hash, "product_digest": digest, "mutant_timeout_seconds": timeout,
        "manifest_mutant_timeout_seconds": manifest["mutantTimeoutSeconds"],
        "baseline_duration_seconds": baseline["durationSeconds"], "passed_method_ids": roster,
        "baseline_bound": True, "admitted_mutant_outcomes": 0, "phase_score": None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--source-archive", type=Path, required=True)
    parser.add_argument("--mutantkit", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = bind(args.run.absolute(), args.source_archive.absolute(), args.mutantkit.absolute())
        print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
    except (OSError, EOFError, AttributeError, KeyError, IndexError, RuntimeError, TypeError, ValueError,
            subprocess.SubprocessError, tarfile.TarError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
