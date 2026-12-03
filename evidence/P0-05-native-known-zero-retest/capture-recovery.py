"""Retain the completed focused stock baseline using the reviewed capture helpers."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shlex
import subprocess
import tempfile
import time
from types import ModuleType


HELPER_SHA256 = "26494b2344c7ea00ee79bf4af6269448042ffb1335e5a8794d552e84611d8750"
SELECTOR = "-only-testing:NavigationStudyUITests/NavigationStudyUITests/testDataStatusSeparatesMissingZeroQueueAndAcknowledgment"
METHOD = SELECTOR.removeprefix("-only-testing:")
KIT_SHA256 = "b838653c3eb201e012127d945a236dddfd991c6f034eab69aca792d77ba08be3"


def engine_command(kit, run):
    return [str(kit), "run", "--project-root", str(run / "Navigation"),
            "--config", str(run / "mutantkit.yml"), "--plan", str(run / "plan.json"),
            "--output", str(run / "results.json"), "--no-resume", "--require-healthy-host"]


def active_engine(pid, expected):
    process = subprocess.run(["ps", "-ww", "-p", str(pid), "-o", "args="], capture_output=True, text=True, timeout=10)
    return process.returncode == 0 and shlex.split(process.stdout.strip()) == expected


def child_arguments(command, destination):
    arguments = shlex.split(command)
    if "-destination" in arguments:
        start = arguments.index("-destination") + 1
        # Darwin ps leaves the space inside the simulator destination unquoted.
        if arguments[start:start + 2] == destination.split(" ", 1):
            arguments[start:start + 2] = [destination]
    if "-resultBundlePath" in arguments:
        result = arguments.index("-resultBundlePath") + 1
        if arguments[result].startswith("/var/folders/") and Path("/var").resolve() == Path("/private/var"):
            arguments[result] = "/private" + arguments[result]
    return arguments


def completed_stock_marker(pid, run, seed):
    worker = run / "Navigation/.mutantkit/sandboxes/sbx_5329196f1d5602f82faf"
    destination = "platform=iOS Simulator,id=" + seed
    build = ["/usr/bin/xcodebuild", "-project", str(worker / "NavigationStudy.xcodeproj"), "build-for-testing",
             "-scheme", "NavigationStudy", "-destination", destination, "-derivedDataPath", str(worker / ".mutantkit/DerivedData")]
    test = ["/usr/bin/xcodebuild", "test-without-building", "-xctestrun",
            str(worker / ".mutantkit/DerivedData/Build/Products/NavigationStudy_iphonesimulator27.2-arm64.xctestrun"),
            "-destination", destination, "-resultBundlePath",
            str(worker / ".mutantkit/Results/mut_3c3330c3b4cfe423.xcresult"), "-collect-test-diagnostics", "never", SELECTOR]
    output = subprocess.check_output(["ps", "-ww", "-axo", "pid=,ppid=,args="], text=True, timeout=10)
    for line in output.splitlines():
        fields = line.split(None, 2)
        if len(fields) == 3 and fields[1] == str(pid):
            arguments = child_arguments(fields[2], destination)
            if arguments and arguments[0] in {
                "/usr/bin/xcodebuild", "/Applications/Xcode.app/Contents/Developer/usr/bin/xcodebuild"
            } and arguments[1:] in (build[1:], test[1:]):
                return {"pid": int(fields[0]), "ppid": pid, "arguments": arguments}
    return None


def capture(run, kit, repository):
    helper_path = repository / "evidence/P0-05-native-confirmed-campaign/capture-baseline.py"
    source = helper_path.read_bytes()
    if helper_path.resolve(strict=True) != helper_path or sha256(source).hexdigest() != HELPER_SHA256:
        raise ValueError("The reviewed stock capture helper differs")
    helper = ModuleType("reviewed_capture")
    exec(compile(source, str(helper_path), "exec", dont_inherit=True), helper.__dict__)
    helper.require(helper.digest(helper.direct_file(kit)) == KIT_SHA256, "The pinned engine differs")
    helper.require(run.resolve(strict=True) == run, "Use the direct campaign directory")
    pid = int(helper.direct_file(run / "engine-pid.txt").read_text())
    seed = helper.direct_file(run / "seed-device.txt").read_text().strip()
    expected = engine_command(kit, run)
    marker = None
    terminal = ("results.json", "exit.txt", "exited-at.txt", "cleanup-exit.txt")
    while active_engine(pid, expected) and not any((run / name).exists() or (run / name).is_symlink() for name in terminal):
        marker = completed_stock_marker(pid, run, seed)
        if marker:
            break
        time.sleep(1)
    helper.require(marker is not None, "The completed stock baseline was not observed before engine closure")
    sandboxes = run / "Navigation/.mutantkit/sandboxes"
    bundle = sandboxes / helper.BASELINE_SANDBOX / ".mutantkit/Results/baseline.xcresult"
    products = sandboxes / helper.CLEAN_PRODUCTS
    helper.direct_file(products / helper.XCTESTRUN)
    for binary in helper.BINARIES:
        helper.direct_file(products / "Debug-iphonesimulator" / binary)
    with tempfile.TemporaryDirectory(prefix="focused-stock.", dir=run) as temporary:
        snapshot = Path(temporary) / "baseline"
        snapshot.mkdir()
        bundle_hashes = helper.retain_tree(bundle, snapshot / "baseline.xcresult")
        product_hashes = helper.retain_tree(products, snapshot / "clean-products")
        summary, tests = helper.export_tests(snapshot / "baseline.xcresult", snapshot)
        methods = helper.verify_roster(summary, tests, {METHOD})
        device = helper.verify_destination(summary, run, json.loads(helper.direct_file(run / "runtime.json").read_bytes()))
        helper.require(active_engine(pid, expected) and
                       not any((run / name).exists() or (run / name).is_symlink() for name in terminal),
                       "The focused engine closed during stock capture")
        receipt = {"engine_pid": pid, "engine_arguments": expected, "completed_stock_marker": marker,
                   "helper_sha256": HELPER_SHA256, "original_bundle": str(bundle), "original_clean_products": str(products),
                   "bundle_file_sha256": bundle_hashes, "clean_product_files_sha256": product_hashes,
                   "export_sha256": {name: helper.digest(snapshot / (name + ".json")) for name in ("summary", "tests")},
                   "passed_method_ids": methods, "device": device, "admitted_mutant_outcomes": 0, "phase_score": None}
        (snapshot / "capture.json").write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
        destination = run / "stock-retained"
        destination.mkdir(mode=0o700)
        snapshot.rename(destination / "baseline")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", required=True, type=Path)
    parser.add_argument("--mutantkit", required=True, type=Path)
    parser.add_argument("--repository", required=True, type=Path)
    arguments = parser.parse_args()
    try:
        capture(arguments.run, arguments.mutantkit, arguments.repository)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
