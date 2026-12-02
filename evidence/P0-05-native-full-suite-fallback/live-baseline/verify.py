"""Reconcile the separately published actual full-suite stock capture."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile


AREA = Path(__file__).resolve().parents[2]
FALLBACK = "P0-05-native-full-suite-fallback"
BINDER = "P0-05-native-fallback-baseline-binding/verify.py"
STARTUP = f"{FALLBACK}/live-start/startup.json"
PINS = {
    f"{FALLBACK}/runtime.py": "b0dde220bd7d720e48a2a71c73fbe1aca8a533833e61b88db9436c47004cfaa5",
    BINDER: "c82f47ef686daa4191f18039a929b4bf8534dcd8a3fb0b17dbe4a05e9dff2b45",
    STARTUP: "83b286c71abb8c8a1f1a77b1fee71080e28acd1d0ec36a8483167b591da9fe14",
}
CAPTURE = "e1d6fab5da6a2b9a6ef6c436d09e73b0e34ab5fb53fc709be0798c3e9832faad"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def trusted(name):
    path = AREA / name
    require(path.is_file() and path.resolve(strict=True) == path, f"Expected one direct reviewed input {name}")
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == PINS[name], f"Reviewed input differs at {name}")
    return path, raw


def reviewed(name):
    path, raw = trusted(name)
    namespace = {"__name__": "p0_retained_baseline", "__file__": str(path)}
    exec(compile(raw, str(path), "exec"), namespace)
    return namespace


def verify_start(run, kit, selection, snapshot, paths, planner):
    _, raw = trusted(STARTUP)
    startup = planner["json_record"](raw)
    workspace, _, result, xctestrun, products = paths
    destination = "platform=iOS Simulator,id=" + selection["seed"]
    baseline = ["/Applications/Xcode.app/Contents/Developer/usr/bin/xcodebuild", "test-without-building",
                "-xctestrun", xctestrun, "-destination", destination, "-resultBundlePath", result,
                "-collect-test-diagnostics", "never"]
    engine = [kit, "run", "--project-root", run / "Navigation", "--config", run / "mutantkit.yml",
              "--plan", run / "plan.json", "--output", run / "results.json", "--no-resume", "--require-healthy-host"]
    require(startup["run_path"] == str(run) and startup["seed"] == selection["seed"]
            and startup["plan_id"] == selection["plan_id"] and startup["work_unit_id"] == selection["work_unit_id"]
            and startup["frozen_revision"] == selection["frozen_revision"]
            and startup["baseline_process_command"] == " ".join(map(str, baseline))
            and startup["engine_command"] == " ".join(map(str, engine))
            and startup["engine_pid"] == snapshot["progress_receipt"]["engine_pid"]
            and startup["engine_pid"] == int(planner["read"](run / "engine-pid.txt"))
            and startup["wrapper_pid"] == int(planner["read"](run / "wrapper-pid.txt"))
            and startup["test_selectors_observed"] == [] and startup["ready_worker_slots"] == 2,
            "The retained baseline differs from the reviewed selector-free launch")
    require(snapshot["original_workspace_path"] == str(workspace)
            and snapshot["original_xcresult_path"] == str(result.relative_to(run))
            and snapshot["original_xctestrun_path"] == str(xctestrun.relative_to(run))
            and snapshot["clean_products_clone_path"] == str(products.relative_to(run)),
            "The retained baseline paths differ from the observed process")
    return startup


def verify_capture_prefix(run, snapshot, capture, runtime):
    marker = snapshot["progress_receipt"]
    length = marker["log_prefix_bytes"]
    require(type(length) is int and 0 < length <= 2 * 1024 * 1024, "The captured progress prefix length differs")
    log = capture["direct_file"](run / "campaign.log")
    with log.open("rb", buffering=0) as stream:
        prefix = stream.read(length)
    require(len(prefix) == length and sha256(prefix).hexdigest() == marker["log_prefix_sha256"],
            "The retained progress prefix differs")
    match = runtime["PROGRESS"].search(prefix)
    require(match is not None and match.end() == length
            and type(marker["completed_candidates_at_marker"]) is int and marker["completed_candidates_at_marker"] == 1
            and tuple(int(value or b"0") for value in match.groups()[:2]) == (1, 13)
            and sum(int(value or b"0") for value in match.groups()[2:]) == 1
            and len(re.findall(rb"^mutants \[", prefix, re.MULTILINE)) == 1
            and match[0].decode().rstrip("\n") == marker["line"], "The first captured candidate progress marker differs")


def collect(run, kit):
    runtime = reviewed(f"{FALLBACK}/runtime.py")
    binder = reviewed(BINDER)
    planner, capture, selection, simulator = runtime["inputs"](run, AREA, kit)
    read = planner["read"]
    decode = planner["json_record"]
    root = run / "baseline-retained" / "baseline"
    file = root / "capture.json"
    raw = read(file)
    require(sha256(raw).hexdigest() == CAPTURE, "The actual retained stock capture differs")
    snapshot = decode(raw)
    attempt_raw = read(run / "baseline-capture-1.json")
    attempt = decode(attempt_raw)
    require(attempt == {"state": "baseline_capture_retained", "passed_method_count": 29,
                        "plan_id": selection["plan_id"], "work_unit_id": selection["work_unit_id"]}
            and type(attempt["passed_method_count"]) is int and read(run / "baseline-capture-1.stderr") == b"",
            "Actual first stock capture attempt differs")
    inputs = binder["hash_files"](run, binder["CAPTURE_INPUTS"], capture)
    plan = decode(read(run / "plan.json"))
    require(inputs == snapshot["input_sha256"] and inputs["plan.json"] == selection["fallback_plan_sha256"]
            and snapshot["configuration_hash"] == plan["configurationHash"]
            and snapshot["plan_id"] == plan["planID"] == selection["plan_id"]
            and snapshot["work_unit_id"] == selection["work_unit_id"]
            and snapshot["terminal_binding_pending"] is True and [point["id"] for point in plan["mutations"]] == selection["ordered_ids"],
            "The retained baseline differs from the reviewed eight-point inputs")
    startup = verify_start(run, kit, selection, snapshot, binder["expected_workspace"](run, capture), planner)
    verify_capture_prefix(run, snapshot, capture, runtime)
    methods = capture["declared_methods"](run)
    require(methods == set(selection["declared_debug_tests"]) and len(methods) == 29, "The frozen stock test roster differs")

    bundle, products = root / "baseline.xcresult", root / "clean-products"
    result_files, product_files = capture["tree_files"](bundle), capture["tree_files"](products)
    require(result_files == snapshot["bundle_file_sha256"] and product_files == snapshot["clean_product_files_sha256"]
            and capture["XCTESTRUN"] in product_files
            and all("Debug-iphonesimulator/" + name in product_files for name in capture["BINARIES"]),
            "The actual retained stock or pristine product files differ")
    with tempfile.TemporaryDirectory(prefix="p0-fallback-stock-replay.") as directory:
        stage = Path(directory).resolve()
        git, revision = capture["frozen_git"](run)
        _, files = capture["verify_frozen_source"](run, stage, methods, git, revision)
        require(revision == selection["frozen_revision"] and files == selection["frozen_files"] == snapshot["detached_source_files_sha256"],
                "The retained source scope differs from the reviewed Git tree")
        summary, tests = capture["export_tests"](bundle, stage)
        fresh_exports = binder["hash_files"](stage, ("summary.json", "tests.json"), capture)

    roster = capture["verify_roster"](summary, tests, methods)
    device = capture["verify_destination"](summary, run, simulator)
    launch_receipt = read(run / "started-at.txt")
    launch_time = datetime.strptime(launch_receipt.decode().strip(), "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
    observed_time = datetime.fromisoformat(startup["observed_at_utc"]).timestamp()
    now = datetime.now(timezone.utc).timestamp()
    require(roster == snapshot["passed_method_ids"] and device == snapshot["device"]
            and launch_time <= summary["startTime"] < summary["finishTime"] <= now
            and launch_time <= observed_time <= summary["finishTime"], "The stock result differs from its observed invocation")
    require(read(file) == raw and read(run / "baseline-capture-1.json") == attempt_raw
            and read(run / "baseline-capture-1.stderr") == b"" and read(run / "started-at.txt") == launch_receipt
            and fresh_exports == snapshot["export_sha256"] == binder["hash_files"](root, ("summary.json", "tests.json"), capture)
            and inputs == binder["hash_files"](run, binder["CAPTURE_INPUTS"], capture)
            and result_files == capture["tree_files"](bundle) and product_files == capture["tree_files"](products),
            "The retained baseline or its inputs changed during replay")
    verify_capture_prefix(run, snapshot, capture, runtime)
    return {
        "plan_id": selection["plan_id"], "work_unit_id": selection["work_unit_id"], "frozen_revision": revision,
        "frozen_native_tree": selection["frozen_native_tree"], "capture_sha256": CAPTURE, "startup_sha256": PINS[STARTUP],
        "progress_marker": snapshot["progress_receipt"], "stock_methods": roster, "device": device,
        "test_started": summary["startTime"], "test_finished": summary["finishTime"],
        "result_file_count": len(result_files), "product_file_count": len(product_files),
        "export_sha256": snapshot["export_sha256"], "terminal_binding_pending": True,
        "admitted_outcomes": 0, "phase_score": None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--mutantkit", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = collect(args.run.absolute(), args.mutantkit.absolute())
        print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
    except (OSError, EOFError, KeyError, TypeError, AttributeError, ValueError, tarfile.TarError,
            subprocess.SubprocessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
