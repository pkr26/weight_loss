"""Verify the frozen native fallback scope and derive its exact work unit."""

import argparse
import gzip
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile
import xml.etree.ElementTree as ET
import zlib


REVISION = "20575840daedb99fd160d3f7749888261ead332a"
NATIVE_TREE = "7c6791f3429e0479864e9ceeef2e2b0abd66302d"
SEALED_PLAN = "4f89cff93768268924f578fc6410d111c17f8d645fc43f014a891ce3ab98ed7a"
SEALED_REPORT = "0f633c68e0a44b71ec1f0181f580c4dd73afcc0b15a12026f3e63684c9db208e"
SEALED_RECONCILIATION = "784f8840ec224109f601e3511762f1aa6b1aab4abd98325d673d1ef72cef48b5"
CAPTURE = "26494b2344c7ea00ee79bf4af6269448042ffb1335e5a8794d552e84611d8750"
TEMPLATE = "af6fa101e860b9f04840bfa6959efdd8e8bd7e8edc638dd6768a83bc5dab832c"
KIT = "b838653c3eb201e012127d945a236dddfd991c6f034eab69aca792d77ba08be3"
MAX_JSON = 2 * 1024 * 1024
TARGET = "NavigationStudyUITests"
POINTS = {"mut_02753abeb94e1c22": "flaky", "mut_0e2a98617af84ca9": "infrastructureFailure",
          "mut_3038ff33a9a96456": "survived", "mut_5df9477a163f6899": "survived",
          "mut_c5c930a571a8a25e": "noCoverage", "mut_cabe4d320c1296e5": "survived",
          "mut_e693b770de5dc684": "survived", "mut_fb984bd31867ca39": "survived"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path, limit=MAX_JSON):
    require(path.is_file() and path.resolve(strict=True) == path, f"Expected a direct evidence file at {path.name}")
    with path.open("rb") as source:
        raw = source.read(limit + 1)
    require(len(raw) <= limit, f"Evidence exceeds the bound for {path.name}")
    return raw


def json_record(raw):
    def fields(items):
        result = dict(items)
        require(len(result) == len(items), "Duplicate native evidence field")
        return result

    def invalid(value):
        raise ValueError(f"Invalid native evidence constant {value}")

    record = json.loads(raw, object_pairs_hook=fields, parse_constant=invalid)
    require(isinstance(record, dict), "Expected a native evidence object")
    return record


def sealed_json(path, digest):
    raw = read(path)
    if path.suffix == ".gz":
        with gzip.GzipFile(fileobj=BytesIO(raw), mode="rb") as compressed:
            raw = compressed.read(MAX_JSON + 1)
    require(len(raw) <= MAX_JSON and sha256(raw).hexdigest() == digest, f"Changed sealed {path.name}")
    return json_record(raw)


def frozen_source(run, repository, evidence):
    path = evidence / "P0-05-native-confirmed-campaign" / "capture-baseline.py"
    raw = read(path)
    require(sha256(raw).hexdigest() == CAPTURE, "Changed reviewed baseline source helper")
    capture = {"__name__": "p0_frozen_source", "__file__": str(path)}
    exec(compile(raw, str(path), "exec"), capture)
    git = ["git", "--no-replace-objects", "-C", str(repository)]
    ref = f"{REVISION}:Prototypes/Navigation"
    require(subprocess.check_output(git + ["rev-parse", ref], timeout=15).decode().strip() == NATIVE_TREE
            and read(run / "revision.txt").decode().strip() == REVISION
            and read(run / "source-tree.txt").decode().strip() == NATIVE_TREE
            and read(run / "repository.txt").decode().strip() == str(repository), "Frozen fallback Git identity differs")
    project = run / "Navigation"
    actual = capture["tree_files"](project)
    with tempfile.TemporaryDirectory(dir=run) as scratch:
        replica = Path(scratch) / "native.tar"
        with replica.open("xb") as output:
            subprocess.run(git + ["archive", ref], stdout=output, check=True, timeout=20)
        require(len(actual) == 22 and capture["archive_hashes"](replica) == capture["archive_hashes"](run / "native-source.tar") == actual,
                "Fallback source differs from the frozen Git archive")
    return actual


def roster(project, sealed_root):
    source = read(project / "NativeUITests" / f"{TARGET}.swift").decode()
    names = re.findall(r"^[ \t]*func (test\w+)\(\)", source, re.MULTILINE | re.ASCII)
    methods = sorted(f"{TARGET}/{TARGET}/{name}" for name in names)
    require(len(methods) == len(set(methods)) == 29
            and methods == sorted(read(sealed_root / "declared-debug-tests.txt").decode().splitlines()), "Fallback XCTest roster differs")
    file = project / "NavigationStudy.xcodeproj" / "xcshareddata" / "xcschemes" / "NavigationStudy.xcscheme"
    scheme = ET.fromstring(read(file))
    action = scheme.find("TestAction")
    targets = action.findall("Testables/TestableReference") if action is not None else []
    require(len(targets) == 1 and targets[0].get("skipped") == "NO"
            and targets[0].get("parallelizable") == "NO" and action.get("buildConfiguration") == "Debug"
            and targets[0].find("BuildableReference").get("BlueprintName") == TARGET
            and not action.findall(".//SkippedTests") and not action.findall(".//SelectedTests"),
            "Fallback Debug scheme test target or selection differs")
    return methods


def derive(original, report, reconciliation, full):
    expected_counts = {"killedByAssertion": 59, "survived": 5, "flaky": 1, "infrastructureFailure": 1, "noCoverage": 1}
    require(original["planID"] == report["planID"] == reconciliation["plan_id"] == "plan_baa75f5fa5ec80a6"
            and len(original["mutations"]) == len(report["results"]) == 67
            and reconciliation["planned"] == 67 and reconciliation["terminal_exit"] == reconciliation["cleanup_exit"] == 0
            and not reconciliation["integrity_errors"] and reconciliation["phase_score"] is None
            and reconciliation["raw_outcomes"] == expected_counts, "Sealed native parent report differs")
    archived_points = {point["id"]: point for point in original["mutations"]}
    observed = {row["point"]["id"]: row for row in report["results"]}
    require(len(archived_points) == len(observed) == 67 and observed.keys() == archived_points.keys()
            and all(row["origin"] == "fresh" and row["point"] == archived_points[identifier] for identifier, row in observed.items())
            and {identifier: row["outcome"] for identifier, row in observed.items() if row["outcome"] != "killedByAssertion"} == POINTS,
            "Fallback non-kill outcome inventory differs")
    require(all(full[key] == original[key] for key in ("mutations", "sourceFileHashes", "operators", "toolchain", "schemaVersion"))
            and all(plan["skipped"] == [] and plan.get("budgetInclusionReasons", []) == [] for plan in (original, full)),
            "Fresh full plan differs from the frozen mutation points")
    selected = [point for point in full["mutations"] if point["id"] in POINTS]
    identifiers = [point["id"] for point in selected]
    require(len(identifiers) == len(POINTS) and set(identifiers) == POINTS.keys(), "Fallback work unit is incomplete")
    # The pinned engine derives the work-unit ID from the preserved full plan ID and ordered point IDs.
    work_unit = sha256("\x1f".join([full["planID"], *identifiers]).encode("ascii")).hexdigest()[:16]
    return {**full, "mutations": selected}, work_unit, identifiers


def write(path, record):
    raw = (json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("ascii")
    with path.open("xb") as output:
        output.write(raw)
    return sha256(raw).hexdigest()


def command(kit, run, verb, path=None):
    arguments = [str(kit), verb, "--project-root", str(run / "Navigation"), "--config", str(run / "mutantkit.yml"), "--json"]
    if path is not None:
        arguments.extend(["--plan", str(path)])
    return json_record(subprocess.check_output(arguments, timeout=30))


def replan(kit, run, full):
    with tempfile.TemporaryDirectory(dir=run) as scratch:
        path = Path(scratch) / "full-plan.json"
        subprocess.check_output([str(kit), "plan", "--project-root", str(run / "Navigation"),
                                 "--config", str(run / "mutantkit.yml"), "--output", str(path)], timeout=30)
        fresh = json_record(read(path))
    require({key: value for key, value in fresh.items() if key != "createdAt"}
            == {key: value for key, value in full.items() if key != "createdAt"},
            "Fresh full plan does not reproduce the exact resolved fallback configuration")


def verified(reply, full, count):
    require(reply["valid"] is True and reply["compatibility"] == "match" and reply["planID"] == full["planID"]
            and type(reply["mutationCount"]) is int and reply["mutationCount"] == count
            and all(reply[name] == [] for name in ("anchorViolations", "idViolations", "missingFiles")), "Fallback plan verification did not close")


def prepare(run, repository, kit, evidence):
    require(run == run.resolve(strict=True) and repository == repository.resolve(strict=True)
            and kit == kit.resolve(strict=True), "Fallback inputs require direct absolute paths")
    require(sha256(read(kit, 128 * 1024 * 1024)).hexdigest() == KIT, "Expected the pinned MutantKit executable")
    path = run / "fallback-plan.json"
    require(not os.path.lexists(path), "Fallback plan already exists")
    template = read(evidence.parent / "config" / "mutation-plan.P0-native-fallback.yml")
    require(sha256(template).hexdigest() == TEMPLATE, "Changed reviewed fallback configuration template")
    seed = read(run / "seed-device.txt").decode().strip()
    require(re.fullmatch(r"[0-9A-F]{8}(?:-[0-9A-F]{4}){3}-[0-9A-F]{12}", seed)
            and template.count(b"__P0_SIMULATOR_UDID__") == 1, "Fallback seed or template differs")
    config = read(run / "mutantkit.yml")
    require(config == template.replace(b"__P0_SIMULATOR_UDID__", seed.encode("ascii")), "Resolved fallback configuration differs")
    validate = command(kit, run, "config")
    expected_warning = {"path": "tests.targets", "severity": "warning",
                        "message": "No explicit test target is configured; xcodebuild may execute every test target in the scheme."}
    require(validate["valid"] is True and validate["issues"] == [expected_warning], "Unexpected fallback configuration result")
    source = frozen_source(run, repository, evidence)
    terminal = evidence / "P0-05-native-confirmed-campaign" / "terminal"
    methods = roster(run / "Navigation", terminal)
    original = sealed_json(terminal / "plan.json.gz", SEALED_PLAN)
    seal = sealed_json(terminal / "results.json.gz", SEALED_REPORT)
    record = sealed_json(terminal / "terminal-reconciliation.json", SEALED_RECONCILIATION)
    full_path = run / "full-plan.json"
    full_raw = read(full_path)
    full = json_record(full_raw)
    require(full["projectRoot"] == str(run / "Navigation"), "Fresh plan source location differs")
    replan(kit, run, full)
    fresh = command(kit, run, "verify", full_path)
    verified(fresh, full, 67)
    subset, work_unit, identifiers = derive(original, seal, record, full)
    with tempfile.TemporaryDirectory(dir=run) as staging:
        staged = Path(staging) / path.name
        digest = write(staged, subset)
        scoped = command(kit, run, "verify", staged)
        verified(scoped, full, len(POINTS))
        os.link(staged, path)
    return {"sealed_plan_sha256": SEALED_PLAN, "sealed_report_sha256": SEALED_REPORT,
            "frozen_revision": REVISION, "frozen_native_tree": NATIVE_TREE, "frozen_files": source,
            "config_template_sha256": TEMPLATE, "resolved_config_sha256": sha256(config).hexdigest(),
            "full_plan_sha256": sha256(full_raw).hexdigest(),
            "fallback_plan_sha256": digest, "plan_id": full["planID"], "work_unit_id": work_unit,
            "configuration_verification": validate, "full_verification": fresh, "fallback_verification": scoped, "original_outcomes": POINTS,
            "ordered_ids": identifiers, "declared_debug_tests": methods, "seed": seed, "admitted_outcomes": 0, "phase_score": None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--repository", type=Path, required=True)
    parser.add_argument("--mutantkit", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = prepare(args.run, args.repository, args.mutantkit, Path(__file__).resolve().parents[1])
        print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
    except (OSError, EOFError, KeyError, TypeError, AttributeError, ValueError, ET.ParseError, tarfile.TarError,
            zlib.error, subprocess.SubprocessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
