"""Verify the reviewed fallback inputs and capture its closed XCTest baseline."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile


SELECTION = "48f21f84de603db3d265dac4a97c5eb170c35b42cef4c244c6f8ccec3ba149a4"
PREPARE = "1b02e984efd173520fd3c436fe6dd7145bb7d03c34dae383fa42c530a0fc5034"
CAPTURE = "26494b2344c7ea00ee79bf4af6269448042ffb1335e5a8794d552e84611d8750"
RUNTIME_ID = "com.apple.CoreSimulator.SimRuntime.iOS-27-2"
INPUTS = {"mutantkit.yml": "resolved_config_sha256", "full-plan.json": "full_plan_sha256",
          "fallback-plan.json": "fallback_plan_sha256"}
RECEIPTS = ("plan.json", "declared-debug-tests.txt", "results.json", "campaign.log", "exit.txt", "cleanup-exit.txt",
            "started-at.txt", "exited-at.txt", "wrapper-pid.txt", "engine-pid.txt", "remaining-seed-or-clones.json",
            "runtime.py", "owned-launch-preflight.json", "input-sha256.txt", "baseline-retained", "seed-boot.log",
            "seed-appearance.txt", "seed-text-size.txt", "seed-shutdown.log", "seed-delete.log", "settling-samples.txt",
            "input-verification.txt", "frozen-source-symlinks.txt", "full-source-verification.txt", "invocation-clones.json",
            "launch-ready.json", "baseline-capture-status.json")
DURATION = r"[0-9]+(?:h[0-5][0-9]m|m[0-5][0-9]s|s)"
PROGRESS = re.compile((rf"^mutants \[([1-8])/8\] ([0-9]+)% — elapsed {DURATION}, ETA ~{DURATION}"
                       r" — killed ([0-9]+), survived ([0-9]+)(?:, unviable ([1-9][0-9]*))?"
                       r"(?:, unstable ([1-9][0-9]*))?(?:, not materialized ([1-9][0-9]*))?"
                       r"(?:, other ([1-9][0-9]*))?\n").encode(), re.MULTILINE)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def reviewed(path, expected):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == expected, f"Changed reviewed fallback helper {path.name}")
    scope = {"__name__": "p0_reviewed_fallback", "__file__": str(path)}
    exec(compile(raw, str(path), "exec"), scope)
    return scope


def inputs(run, evidence, kit):
    scope = evidence / "P0-05-native-full-suite-fallback"
    planner = reviewed(scope / "prepare.py", PREPARE)
    capture = reviewed(evidence / "P0-05-native-confirmed-campaign" / "capture-baseline.py", CAPTURE)
    read = planner["read"]
    original = read(scope / "selection.json")
    require(run.is_dir() and run == run.resolve(strict=True) and sha256(original).hexdigest() == SELECTION
            and read(run / "selection.json") == original, "Fallback selection inputs differ from the reviewed record")
    selection = planner["json_record"](original)
    require(len(selection["ordered_ids"]) == 8 and selection["admitted_outcomes"] == 0 and selection["phase_score"] is None
            and read(run / "seed-device.txt").decode().strip() == selection["seed"], "Fallback selection scope differs")
    require(sha256(read(kit, 128 * 1024 * 1024)).hexdigest() == planner["KIT"], "Fallback executable differs from the pin")
    require(all(sha256(read(run / name)).hexdigest() == selection[field] for name, field in INPUTS.items()),
            "Reviewed plan or configuration changed")
    runtime = planner["json_record"](read(run / "runtime.json"))
    require(runtime["identifier"] == RUNTIME_ID and runtime["version"] == "27.2" and runtime["buildversion"] == "24B8117"
            and runtime["isAvailable"] is True, "Reviewed fallback simulator runtime differs")
    return planner, capture, selection, runtime


def check(run, repository, kit, evidence, *, ready=False):
    planner, _, selection, _ = inputs(run, evidence, kit)
    if ready:
        for name in ("results.json", "campaign.log", "exit.txt", "exited-at.txt", "cleanup-exit.txt", "wrapper-pid.txt",
                     "engine-pid.txt", "started-at.txt", "baseline-retained", "baseline-capture-status.json"):
            require(not os.path.lexists(run / name), f"Fallback engine receipt already exists: {name}")
        require(sha256(planner["read"](run / "plan.json")).hexdigest() == selection["fallback_plan_sha256"]
                and planner["read"](run / "declared-debug-tests.txt").decode().splitlines() == selection["declared_debug_tests"],
                "The engine plan or declared roster changed before launch")
    else:
        for name in RECEIPTS:
            require(not os.path.lexists(run / name), f"Fallback launch receipt already exists: {name}")
        require(not any(run.glob("baseline-capture-*")) and not any(run.glob("verified-source.*")),
                "Fallback capture or source receipts already exist")
    require(planner["frozen_source"](run, repository, evidence) == selection["frozen_files"], "The fallback source changed after preflight")
    methods = planner["roster"](run / "Navigation", evidence / "P0-05-native-confirmed-campaign" / "terminal")
    require(methods == selection["declared_debug_tests"], "The fallback XCTest roster changed after preflight")
    observed = subprocess.check_output(["xcodebuild", "-version"], timeout=15)
    require(observed == planner["read"](run / "xcode-version.txt") == b"Xcode 27.2\nBuild version 27B52\n", "Fallback Xcode build differs")
    planner["verified"](planner["command"](kit, run, "verify", run / "fallback-plan.json"), {"planID": selection["plan_id"]}, 8)
    devices = planner["json_record"](subprocess.check_output(["xcrun", "simctl", "list", "devices", "-j"], timeout=15))["devices"]
    all_devices = [item for group in devices.values() for item in group]
    seed = [item for item in devices[RUNTIME_ID] if item["udid"] == selection["seed"]]
    expected_state = "Booted" if ready else "Shutdown"
    require(len(seed) == 1 and seed[0]["name"] == "P0 Full Suite Fallback " + run.name.rsplit(".", 1)[-1]
            and seed[0]["isAvailable"] is True and seed[0]["state"] == expected_state
            and seed[0]["deviceTypeIdentifier"] == "com.apple.CoreSimulator.SimDeviceType.iPhone-17e", "Owned fallback seed differs")
    require(not any(item["name"].startswith("mutantkit-clone-") or (item["udid"] != selection["seed"]
                    and item["state"] in {"Booted", "Booting"}) for item in all_devices),
            "The fallback requires an idle host simulator list")
    return {"plan_id": selection["plan_id"], "work_unit_id": selection["work_unit_id"], "seed": seed[0],
            "checked_methods": len(methods), "ordered_ids": selection["ordered_ids"], "state": "launch_inputs_verified"}


def progress(run, capture, kit):
    require(not any(os.path.lexists(run / name) for name in ("results.json", "exit.txt", "exited-at.txt", "cleanup-exit.txt")),
            "Capture the baseline before fallback teardown")
    pid = capture["direct_file"](run / "engine-pid.txt").read_text().strip()
    require(re.fullmatch(r"[1-9][0-9]{0,8}", pid), "Fallback engine PID differs")
    command = subprocess.check_output(["/bin/ps", "-ww", "-p", pid, "-o", "command="], text=True, timeout=10).strip()
    expected = [str(kit), "run", "--project-root", str(run / "Navigation"), "--config", str(run / "mutantkit.yml"),
                "--plan", str(run / "plan.json"), "--output", str(run / "results.json"), "--no-resume", "--require-healthy-host"]
    require(command == " ".join(expected), "The expected fallback engine is no longer active")
    log = capture["direct_file"](run / "campaign.log").read_bytes()
    require(re.search(rb"^mutants \[8/8\] ", log, re.MULTILINE) is None, "Capture the baseline before the last fallback candidate completes")
    matches = list(PROGRESS.finditer(log))
    require(matches, "The fallback has no completed candidate progress receipt")
    require(len(matches) == len(re.findall(rb"^mutants \[[0-9]+/8\] ", log, re.MULTILINE)),
            "The fallback progress receipt format differs")
    previous = [0] * 6
    for ordinal, item in enumerate(matches, 1):
        completed, percent, *counts = (int(value or b"0") for value in item.groups())
        require(completed == ordinal and percent == (100 * ordinal + 4) // 8 and sum(counts) == ordinal
                and all(current >= earlier for current, earlier in zip(counts, previous)),
                "The fallback progress receipt counters differ")
        previous = counts
    marker = matches[0]
    prefix = log[:marker.end()]
    return {"engine_pid": int(pid), "completed_candidates_at_marker": int(marker[1]), "log_prefix_bytes": len(prefix),
            "log_prefix_sha256": sha256(prefix).hexdigest(), "line": marker[0].decode().rstrip("\n")}


def preserve(run, output, kit, evidence):
    planner, capture, selection, runtime = inputs(run, evidence, kit)
    require(output.parent == output.parent.resolve(strict=True) and not os.path.lexists(output)
            and not output.is_relative_to(run / "Navigation"), "Use a new output outside the fallback build tree")
    marker = progress(run, capture, kit)
    plan = planner["read"](run / "plan.json")
    require(sha256(plan).hexdigest() == selection["fallback_plan_sha256"], "Launched fallback plan differs")
    methods = capture["declared_methods"](run)
    require(methods == set(selection["declared_debug_tests"]) and len(methods) == 29, "Launched fallback roster differs")
    sandboxes = run / "Navigation" / ".mutantkit" / "sandboxes"
    workspace = sandboxes / capture["BASELINE_SANDBOX"]
    bundle = workspace / ".mutantkit" / "Results" / "baseline.xcresult"
    origin = workspace / ".mutantkit" / "DerivedData" / "Build" / "Products" / capture["XCTESTRUN"]
    products = sandboxes / capture["CLEAN_PRODUCTS"]
    capture["direct_file"](origin)
    capture["direct_file"](products / capture["XCTESTRUN"])
    for path in capture["BINARIES"]:
        capture["direct_file"](products / "Debug-iphonesimulator" / path)
    names = ("selection.json", "full-plan.json", "fallback-plan.json", "plan.json", "native-source.tar", "mutantkit.yml",
             "runtime.json", "declared-debug-tests.txt", "seed-device.txt", "source-tree.txt", "revision.txt", "repository.txt")
    before = {name: capture["digest"](capture["direct_file"](run / name)) for name in names}
    git, revision = capture["frozen_git"](run)
    require(revision == selection["frozen_revision"], "Launched fallback revision differs")
    with tempfile.TemporaryDirectory(prefix="fallback-baseline.", dir=output.parent) as scratch:
        stage = Path(scratch)
        source, source_hashes = capture["verify_frozen_source"](run, stage, methods, git, revision)
        require(source_hashes == selection["frozen_files"], "Live fallback detached source differs")
        snapshot = stage / "baseline"
        snapshot.mkdir()
        copied = snapshot / bundle.name
        bundle_hashes = capture["retain_tree"](bundle, copied)
        product_hashes = capture["retain_tree"](products, snapshot / "clean-products")
        summary, tests = capture["export_tests"](copied, snapshot)
        passed = capture["verify_roster"](summary, tests, methods)
        device = capture["verify_destination"](summary, run, runtime)
        require(before == {name: capture["digest"](capture["direct_file"](run / name)) for name in names}
                and capture["tree_files"](source) == source_hashes and progress(run, capture, kit) == marker,
                "Fallback inputs changed during the baseline capture")
        receipt = {"plan_id": selection["plan_id"], "work_unit_id": selection["work_unit_id"],
                   "configuration_hash": json.loads(plan)["configurationHash"],
                   "input_sha256": before, "detached_source_files_sha256": source_hashes,
                   "progress_receipt": marker, "original_workspace_path": str(workspace),
                   "original_xcresult_path": str(bundle.relative_to(run)), "original_xctestrun_path": str(origin.relative_to(run)),
                   "clean_products_clone_path": str(products.relative_to(run)), "clean_product_files_sha256": product_hashes,
                   "bundle_file_sha256": bundle_hashes,
                   "export_sha256": {name: capture["digest"](snapshot / name) for name in ("summary.json", "tests.json")},
                   "passed_method_ids": passed, "device": device, "terminal_binding_pending": True}
        (snapshot / "capture.json").write_text(json.dumps(receipt, indent=2, sort_keys=True, allow_nan=False) + "\n")
        output.mkdir()
        try:
            snapshot.rename(output / "baseline")
        except OSError:
            output.rmdir()
            raise
    return {"plan_id": selection["plan_id"], "work_unit_id": selection["work_unit_id"],
            "passed_method_count": len(passed), "state": "baseline_capture_retained"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", required=True, type=Path)
    parser.add_argument("--mutantkit", required=True, type=Path)
    parser.add_argument("--evidence", type=Path, default=Path(__file__).resolve().parents[1])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check-repository", type=Path)
    mode.add_argument("--ready-repository", type=Path)
    mode.add_argument("--capture", type=Path)
    args = parser.parse_args()
    evidence = args.evidence
    try:
        repository = args.check_repository or args.ready_repository
        result = (check(args.run, repository, args.mutantkit, evidence, ready=args.ready_repository is not None)
                  if repository else preserve(args.run, args.capture, args.mutantkit, evidence))
        print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
    except (OSError, EOFError, ValueError, TypeError, KeyError, AttributeError, tarfile.TarError, subprocess.SubprocessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
