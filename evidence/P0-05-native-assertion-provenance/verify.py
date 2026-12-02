"""Reconcile actual XCTest assertions with the sealed native mutation observations."""

import argparse
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import tarfile
import zlib


REVISION = "20575840daedb99fd160d3f7749888261ead332a"
TREE = "7c6791f3429e0479864e9ceeef2e2b0abd66302d"
PREPARE = "1b02e984efd173520fd3c436fe6dd7145bb7d03c34dae383fa42c530a0fc5034"
OBSERVATIONS = "1bbd9691a67f3d82abd3f11152dedc8597acf0a27d4d92363b63aa7ef8053cdd"
EXPORTS = "f5589c2fb119a21752c3e4979a636300dc2e18a045d86051fe11bd5e676b120c"
BASELINE = "31938ae45e5bdcde2bf1dd5a430bd56cbedc0db5ff15e6bfb09eef79bcfa1dcf"
MAX_ARCHIVE = 4 * 1024 * 1024
TEST_SOURCE = "NativeUITests/NavigationStudyUITests.swift"
TEST_URL = "test://com.apple.xcode/NavigationStudy/"
SOURCE_FILES = {"PrototypeApp/NavigationStudyApp.swift", "Sources/NavigationUI/NavigationStudyView.swift", "Sources/NavigationUI/StudyFlowView.swift"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return "sha256:" + sha256(raw).hexdigest()


def read_archive(path, expected, read):
    raw = read(path)
    require(sha256(raw).hexdigest() == expected, f"Changed archived native evidence {path.name}")
    with gzip.GzipFile(fileobj=BytesIO(raw), mode="rb") as container:
        expanded = container.read(MAX_ARCHIVE + 1)
    require(len(expanded) <= MAX_ARCHIVE, "Native evidence archive expansion exceeds its bound")
    members = {}
    with tarfile.open(fileobj=BytesIO(expanded), mode="r:") as archive:
        for item in archive:
            path = PurePosixPath(item.name)
            require(item.isfile() and item.sparse is None and not path.is_absolute() and ".." not in path.parts
                    and path.as_posix() == item.name and item.name not in members and 0 < item.size <= MAX_ARCHIVE,
                    "Native evidence archive has an unexpected member")
            with archive.extractfile(item) as source:
                body = source.read(item.size + 1)
            require(len(body) == item.size, "Native evidence archive member is incomplete")
            members[item.name] = body
        require(expanded[archive.offset:archive.offset + 1024] == bytes(1024) and not expanded[archive.offset:].strip(b"\0"),
                "Native evidence archive framing differs")
    return members


def inputs(evidence):
    file = evidence / "P0-05-native-full-suite-fallback" / "prepare.py"
    raw = file.read_bytes()
    require(sha256(raw).hexdigest() == PREPARE, "Changed reviewed native input reader")
    planner = {"__name__": "p0_reviewed_inputs", "__file__": str(file)}
    exec(compile(raw, str(file), "exec"), planner)
    terminal = evidence / "P0-05-native-confirmed-campaign" / "terminal"
    read = planner["sealed_json"]
    plan = read(terminal / "plan.json.gz", planner["SEALED_PLAN"])
    report = read(terminal / "results.json.gz", planner["SEALED_REPORT"])
    reconciliation = read(terminal / "terminal-reconciliation.json", planner["SEALED_RECONCILIATION"])
    baseline = read(terminal / "baseline-binding.json", BASELINE)
    planner["derive"](plan, report, reconciliation, plan)
    sealed = read_archive(terminal / "sealed-observations.tar.gz", OBSERVATIONS, planner["read"])
    exports = read_archive(terminal / "assertion-exports.tar.gz", EXPORTS, planner["read"])
    return plan, report, baseline, sealed, exports, planner["json_record"]


def frozen_files(repository, plan):
    git = ["git", "--no-replace-objects", "-C", str(repository)]
    ref = f"{REVISION}:Prototypes/Navigation"
    require(subprocess.check_output(git + ["rev-parse", ref], timeout=15).decode().strip() == TREE,
            "Frozen native Git tree differs")
    require(plan["sourceFileHashes"].keys() == SOURCE_FILES, "Frozen native source file scope differs")
    files = {path: subprocess.check_output(git + ["show", f"{ref}/{path}"], timeout=15) for path in sorted(SOURCE_FILES | {TEST_SOURCE})}
    require(all(digest(files[path]) == expected for path, expected in plan["sourceFileHashes"].items()), "Frozen mutation source bytes differ")
    return files


def observe_mutation(row, raw, files, baseline_hash):
    point = row["point"]
    evidence = row["evidence"]
    applied = raw["sourceApplication"]["applied"]["_0"]
    start, end = (point["utf8Range"][key] for key in ("start", "end"))
    stock = files[point["file"]]
    require(type(start) is type(end) is int and 0 <= start < end <= len(stock)
            and stock[start:end] == point["originalText"].encode()
            and stock[:start].count(b"\n") + 1 == point["line"], "Mutation range differs from the frozen source")
    mutated = stock[:start] + point["replacementText"].encode() + stock[end:]
    source_before, source_after = digest(stock), digest(mutated)
    build = raw["build"]["outcome"]["succeeded"]
    require(source_before == point["sourceFileHash"] == evidence["sourceBeforeHash"] == applied["sourceBeforeHash"]
            and source_after == evidence["sourceAfterHash"] == applied["sourceAfterHash"] and source_before != source_after
            and build["buildProductHash"] == applied["buildProductHash"] == evidence["buildProductHash"]
            and build["buildProductHash"] != baseline_hash and re.fullmatch(r"sha256:[0-9a-f]{64}", build["buildProductHash"])
            and build["command"] == evidence["buildCommand"] and build["command"]["exitCode"] == 0
            and build["command"]["executable"] == "/usr/bin/xcodebuild"
            and "build-for-testing" in build["command"]["arguments"], "Mutation application or build receipt differs")
    require(applied["resultArtifact"] == evidence["resultArtifact"], "The primary XCTest bundle reference differs")
    return {"file": point["file"], "line": point["line"], "start": start, "end": end,
            "original": point["originalText"], "replacement": point["replacementText"],
            "source_before_hash": source_before, "source_after_hash": source_after, "build_product_hash": build["buildProductHash"]}


def nodes(item):
    if isinstance(item, dict):
        yield item
        for value in item.values():
            yield from nodes(value)
    elif isinstance(item, list):
        for child in item:
            yield from nodes(child)


def observe_assertion(row, raw, index, members, stock_methods, test_lines, decode):
    identifier = row["point"]["id"]
    evidence = row["evidence"]
    names = row["testSummary"]["failingTests"]
    primary = raw["test"]["run"]
    require(len(names) == 1 and names[0].endswith("()") and names[0][:-2] in stock_methods
            and primary["status"] == "failed" and primary["summary"]["failingTests"] == names
            and primary["command"]["exitCode"] == 65 and primary["command"]["executable"] == "/usr/bin/xcodebuild"
            and primary["command"]["arguments"][0] == "test-without-building"
            and index["engine_failing_tests"] == names and index["archive_path"] == evidence["resultArtifact"]
            and index["source_before_hash"] == evidence["sourceBeforeHash"] and index["source_after_hash"] == evidence["sourceAfterHash"]
            and index["build_product_hash"] == evidence["buildProductHash"] and index["review_questions"] == []
            and index["admitted"] is False, "Primary XCTest failure provenance differs")
    method = names[0][:-2]
    url = TEST_URL + method
    files = {name: members[f"{identifier}/{name}"] for name in ("summary.json", "tests.json", "test-details-1.json")}
    require(sha256(files["summary.json"]).hexdigest() == index["summary_sha256"], "Primary XCTest summary digest differs")
    summary, tests, details = (decode(files[name]) for name in ("summary.json", "tests.json", "test-details-1.json"))
    failures = summary["testFailures"]
    require(summary["result"] == "Failed" and summary["failedTests"] == 1 and summary["skippedTests"] == 0
            and summary["runtimeWarnings"] == [] and len(failures) == 1 and failures[0]["testIdentifierURL"] == url
            and index["xcresult_failures"] == {url: [failures[0]["failureText"]]}
            and details["testIdentifierURL"] == url and details["testResult"] == "Failed", "Primary XCTest artifact reports a different failure")
    listed = [node for node in nodes(tests) if node.get("nodeType") == "Test Case" and node.get("result") == "Failed"]
    require(len(listed) == 1 and listed[0].get("nodeIdentifierURL") == url, "Primary XCTest roster differs")
    message = failures[0]["failureText"]
    frames = [node for node in nodes(details) if node.get("name") == message and node.get("result") == "Failed" and node.get("sourceLocation")]
    require(len(frames) == 1 and frames[0]["nodeType"] == "Test Case Run", "Exactly one attributed XCTest failure detail is required")
    locations = [frames[0]] + [node for node in frames[0].get("children", []) if node.get("nodeType") == "Source Code Reference"]
    source_frames = []
    for frame in locations:
        location = frame["sourceLocation"]
        line = location["lineNumber"]
        require(location["filePath"] == str(Path(primary["command"]["workingDirectory"]) / TEST_SOURCE)
                and type(line) is int and 0 < line <= len(test_lines), "XCTest assertion source frame differs")
        source_frames.append({"line": line, "frozen_source_text": test_lines[line - 1].strip(), "name": frame["name"]})
    return {"method": method, "failure_text": message, "source_file": TEST_SOURCE, "source_frames": source_frames,
            "artifact_sha256": {name: sha256(body).hexdigest() for name, body in files.items()}}


def observe_confirmation(row, raw, method, stock_methods):
    observations = raw["confirmations"]
    require(len(observations) == 1, "Exactly one sealed assertion retest is required")
    confirmation = observations[0]
    named = [method + "()"]
    repeat = confirmation["run"]
    control = confirmation["baselineControl"]
    clean = control["run"]
    selected = control["selectedTests"]
    result = row["evidence"]["assertionKillConfirmation"]
    require(confirmation["kind"] == {"kill": {}} and confirmation["wasBatchAttributed"] is False
            and confirmation["originalFailingTests"] == named and repeat["status"] == "failed"
            and repeat["summary"]["failingTests"] == named and repeat["command"]["exitCode"] == 65
            and repeat["command"]["executable"] == clean["command"]["executable"] == "/usr/bin/xcodebuild"
            and repeat["command"]["arguments"][0] == clean["command"]["arguments"][0] == "test-without-building"
            and control["method"] == "unmutatedBuildProducts"
            and named[0] in selected and len(selected) == len(set(selected)) and all(name[:-2] in stock_methods and name.endswith("()") for name in selected)
            and clean["status"] == "passed" and clean["command"]["exitCode"] == 0 and clean["summary"]["failed"] == 0
            and clean["summary"]["passed"] == clean["summary"]["total"] == len(selected) and clean["summary"]["failingTests"] == [],
            "Sealed repeat or pristine control evidence differs")
    require(result == {"confirmingFailingTests": named, "confirmingStatus": "failed", "disposition": "confirmed",
                       "method": "retestOfBuiltMutant", "primaryFailingTests": named,
                       "control": {"failingTests": [], "method": "unmutatedBuildProducts", "runStatus": "passed",
                                   "selectedTestCount": len(selected), "status": "passedOnBaseline"}},
            "Engine assertion confirmation differs from the sealed observations")
    return {"type": "sealed_typed_observation", "repeat_failed_method": method,
            "pristine_selected_passes": len(selected), "pristine_selected_methods": selected,
            "repeat_declared_bundle": repeat["resultArtifactPath"], "pristine_declared_bundle": clean["resultArtifactPath"]}


def collect(repository, evidence):
    plan, report, baseline, sealed, exports, decode = inputs(evidence)
    files = frozen_files(repository, plan)
    stock = set(baseline["passed_method_ids"])
    baseline_hash = baseline["product_digest"]
    require(len(stock) == len(baseline["passed_method_ids"]) == 29 and baseline["baseline_bound"] is True
            and baseline["phase_score"] is None and baseline["plan_id"] == plan["planID"], "The retained clean baseline differs")
    manifest = decode(sealed["manifest.json"])
    require(digest(sealed["manifest.json"]) == report["evidenceArchive"]["manifestHash"]
            and manifest["runID"] == report["evidenceArchive"]["runID"] and manifest["planID"] == plan["planID"],
            "Sealed native manifest differs")
    entries = {entry["mutationID"]: entry for entry in manifest["entries"]}
    require(len(entries) == len(manifest["entries"]) == 67 and set(sealed) == {"manifest.json"} | {"observations/" + row["file"] for row in entries.values()}
            and len(sealed) == 68, "Sealed native observation inventory differs")
    archived = decode(exports["review-index.json"])
    expected = {row["point"]["id"]: row for row in report["results"] if row["outcome"] == "killedByAssertion"}
    require(len(expected) == archived["exported"] == 59 and archived["unavailable"] == 0 and archived["phase_score"] is None
            and expected.keys() == archived["rows"].keys() and set(exports) == {"review-index.json"} | {
                f"{identifier}/{name}" for identifier in expected for name in ("summary.json", "tests.json", "test-details-1.json")},
            "Primary XCTest archive inventory differs")
    test_lines = files[TEST_SOURCE].decode().splitlines()
    rows = {}
    for identifier, result in expected.items():
        entry = entries[identifier]
        body = sealed["observations/" + entry["file"]]
        observation = decode(body)
        require(digest(body) == entry["hash"] and observation["mutationID"] == identifier and observation["runID"] == manifest["runID"]
                and observation["planID"] == plan["planID"], "An assertion observation differs from its sealed record")
        raw = observation["observations"]
        mutation = observe_mutation(result, raw, files, baseline_hash)
        primary = observe_assertion(result, raw, archived["rows"][identifier], exports, stock, test_lines, decode)
        confirmation = observe_confirmation(result, raw, primary["method"], stock)
        rows[identifier] = {"mutation": mutation, "sealed_observation_hash": entry["hash"], "primary_assertion": primary,
                            "confirmation": confirmation, "admitted": False}
    return {"plan_id": plan["planID"], "run_id": manifest["runID"], "frozen_revision": REVISION, "frozen_tree": TREE,
            "baseline_product_hash": baseline_hash, "test_source_hash": digest(files[TEST_SOURCE]), "assertion_count": len(rows),
            "candidate_assertion_provenance": rows, "admitted_outcomes": 0, "phase_score": None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = collect(args.repository, Path(__file__).resolve().parents[1])
        print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
    except (OSError, EOFError, KeyError, IndexError, TypeError, AttributeError, ValueError, RecursionError, subprocess.SubprocessError,
            tarfile.TarError, zlib.error) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
