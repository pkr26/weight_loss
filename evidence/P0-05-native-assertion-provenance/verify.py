"""Reconcile actual XCTest assertions with the sealed native mutation observations."""

import argparse
from collections import Counter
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
XCTESTRUN = "NavigationStudy_iphonesimulator27.2-arm64.xctestrun"
SIMULATOR = re.compile(r"platform=iOS Simulator,id=([0-9A-F]{8}(?:-[0-9A-F]{4}){3}-[0-9A-F]{12})")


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
    require(file.is_file() and file.resolve(strict=True) == file, "Expected a direct reviewed native input reader")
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


def point_digest(point):
    # MutantKit 1.3.2 hashes this sorted, pretty JSON projection without a final newline.
    fields = ("file", "originalText", "replacementText", "sourceFileHash", "operatorID", "operatorVersion", "executionMode")
    canonical = {field: point[field] for field in fields}
    canonical.update(enclosingDeclaration=point["enclosingDeclaration"]["path"],
                     utf8RangeStart=point["utf8Range"]["start"], utf8RangeEnd=point["utf8Range"]["end"])
    return digest(json.dumps(canonical, indent=2, sort_keys=True, ensure_ascii=False, separators=(",", " : "),
                             allow_nan=False).encode("utf-8"))


def observe_mutation(row, raw, files, baseline_hash, expected_context):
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
    command = build["command"]
    args = command["arguments"]
    workspace = Path(command["workingDirectory"])
    require(len(args) == 9 and SIMULATOR.fullmatch(args[6]) and command["environmentOverrides"] == {}
            and args == ["-project", str(workspace / "NavigationStudy.xcodeproj"), "build-for-testing", "-scheme", "NavigationStudy",
                         "-destination", args[6], "-derivedDataPath", str(workspace / ".mutantkit/DerivedData")],
            "Mutation Xcode build command differs")
    reference = row["mutationRef"]
    identity = {**expected_context, "mutationID": point["id"], "pointDigest": point_digest(point)}
    require(identity == reference == raw["plannedMutation"], "Planned mutation receipt differs")
    fingerprints = {"isolated": {"_0": {"buildProductDiffersFromBaseline": {
        "baselineHash": baseline_hash, "mutantHash": build["buildProductHash"]}}}}
    require(source_before == point["sourceFileHash"] == evidence["sourceBeforeHash"] == applied["sourceBeforeHash"]
            and source_after == evidence["sourceAfterHash"] == applied["sourceAfterHash"] and source_before != source_after
            and build["buildProductHash"] == applied["buildProductHash"] == evidence["buildProductHash"]
            and build["buildProductHash"] != baseline_hash and re.fullmatch(r"sha256:[0-9a-f]{64}", build["buildProductHash"])
            and build["command"] == evidence["buildCommand"] == applied["buildCommand"]
            and type(build["command"]["exitCode"]) is int and build["command"]["exitCode"] == 0
            and build["command"]["executable"] == "/usr/bin/xcodebuild"
            and "build-for-testing" in build["command"]["arguments"]
            and raw["test"]["applicationEvidence"] == applied["applicationEvidence"] == evidence["applicationEvidence"] == fingerprints,
            "Mutation application or build receipt differs")
    require(applied["resultArtifact"] == evidence["resultArtifact"] == f"{point['id']}/{point['id']}.xcresult"
            and applied["sourceDiff"] == evidence["sourceDiff"], "The primary XCTest bundle or source diff differs")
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


def test_command(result, root, role, identifier):
    command = result["command"]
    args = command["arguments"]
    workspace = Path(command["workingDirectory"])
    require(len(args) == 10 and command["executable"] == "/usr/bin/xcodebuild" and command["environmentOverrides"] == {}
            and str(workspace) == command["workingDirectory"] and workspace.parent == root / ".mutantkit" / "sandboxes"
            and re.fullmatch(r"sbx_[0-9a-f]{20}" if role == "primary" else r"prd_[0-9a-f]{20}", workspace.name),
            "XCTest command path or execution scope differs")
    products = workspace / ".mutantkit/DerivedData/Build/Products" if role == "primary" else workspace
    artifact = workspace / ".mutantkit" / "Results" / f"{identifier}.xcresult"
    destination = SIMULATOR.fullmatch(args[4])
    selector = re.fullmatch(r"-only-testing:(NavigationStudyUITests/NavigationStudyUITests/test[0-9A-Za-z_]+)\(\)", args[9])
    require(args[:9] == ["test-without-building", "-xctestrun", str(products / XCTESTRUN), "-destination", args[4],
                         "-resultBundlePath", str(artifact), "-collect-test-diagnostics", "never"]
            and destination is not None and selector is not None
            and result["resultArtifactPath"] in {artifact.as_uri(), artifact.as_uri() + "/"},
            "XCTest command selector, destination or result bundle differs")
    return workspace, selector[1], destination[1]


def failed_method(result, names):
    summary = result["summary"]
    return (result["status"] == "failed" and type(result["command"]["exitCode"]) is int and result["command"]["exitCode"] == 65
            and all(type(summary[field]) is int for field in ("total", "passed", "failed"))
            and (summary["total"], summary["passed"], summary["failed"]) == (1, 0, 1) and summary["failingTests"] == names)


def source_frame(frame, workspace, test_lines):
    location = frame["sourceLocation"]
    line = location["lineNumber"]
    require(location["filePath"] == str(workspace / TEST_SOURCE)
            and type(line) is int and 0 < line <= len(test_lines), "XCTest assertion source frame differs")
    return {"line": line, "frozen_source_text": test_lines[line - 1].strip(), "name": frame["name"]}


def failure_site(node):
    location = node["sourceLocation"]
    return node["name"], location["filePath"], location["lineNumber"]


def observe_assertion(row, raw, index, members, stock_methods, test_lines, decode, root):
    identifier = row["point"]["id"]
    evidence = row["evidence"]
    names = row["testSummary"]["failingTests"]
    primary = raw["test"]["run"]
    execution = raw["test"]["execution"]
    selected = execution["selectedTests"]
    workspace, chosen_method, device = test_command(primary, root, "primary", identifier)
    require(len(names) == 1 and names[0].endswith("()") and names[0][:-2] in stock_methods
            and chosen_method == names[0][:-2] and failed_method(primary, names)
            and primary["command"] == evidence["testCommand"] == raw["sourceApplication"]["applied"]["_0"]["testCommand"]
            and str(workspace) == evidence["buildCommand"]["workingDirectory"]
            and index["engine_failing_tests"] == names and index["archive_path"] == evidence["resultArtifact"]
            and index["source_before_hash"] == evidence["sourceBeforeHash"] and index["source_after_hash"] == evidence["sourceAfterHash"]
            and index["build_product_hash"] == evidence["buildProductHash"] and index["review_questions"] == []
            and index["admitted"] is False, "Primary XCTest failure provenance differs")
    require(execution == {"attribution": "standalone", "selection": "restricted", "selectedTests": selected}
            and selected == sorted(set(selected)) and names[0] in selected
            and all(name[:-2] in stock_methods and name.endswith("()") for name in selected)
            and index["assertion_attribution"] == evidence["assertionKillAttribution"] == {
                "attribution": "standalone", "disposition": "withinSelection", "failingTests": names,
                "selectedTestCount": len(selected), "unmatchedFailingTests": []}, "Primary XCTest execution selection differs")
    method = names[0][:-2]
    url = TEST_URL + method
    files = {name: members[f"{identifier}/{name}"] for name in ("summary.json", "tests.json", "test-details-1.json")}
    require(sha256(files["summary.json"]).hexdigest() == index["summary_sha256"], "Primary XCTest summary digest differs")
    summary, tests, details = (decode(files[name]) for name in ("summary.json", "tests.json", "test-details-1.json"))
    failures = summary["testFailures"]
    require(all(type(summary[field]) is int for field in ("totalTestCount", "failedTests", "passedTests", "skippedTests")),
            "Primary XCTest artifact test counts differ")
    require(summary["result"] == "Failed" and summary["failedTests"] == 1 and summary["skippedTests"] == 0
            and summary["totalTestCount"] == 1 and summary["passedTests"] == 0
            and summary["runtimeWarnings"] == [] and len(failures) == 1 and failures[0]["testIdentifierURL"] == url
            and index["xcresult_failures"] == {url: [failures[0]["failureText"]]}
            and details["testIdentifierURL"] == url and details["testResult"] == "Failed"
            and [item["device"]["deviceId"] for item in summary["devicesAndConfigurations"]] == [device]
            and [item["deviceId"] for item in details["devices"]] == [device], "Primary XCTest artifact reports a different failure")
    listed = [node for node in nodes(tests) if node.get("nodeType") == "Test Case"]
    require(len(listed) == 1 and listed[0].get("result") == "Failed" and listed[0].get("nodeIdentifierURL") == url,
            "Primary XCTest roster differs")
    message = failures[0]["failureText"]
    failed_runs = [node for node in nodes(details) if node.get("nodeType") == "Test Case Run"
                   and node.get("result") == "Failed" and node.get("sourceLocation")]
    frames = [node for node in failed_runs if node.get("name") == message]
    reported = [node for node in nodes(listed[0]) if node.get("nodeType") == "Failure Message"]
    corroborating = [node for node in reported if node.get("name") == message]
    require(len(frames) == len(corroborating) == 1
            and Counter(map(failure_site, failed_runs)) == Counter(map(failure_site, reported)),
            "XCTest failure locations differ between the exports")
    locations = [frames[0]] + [node for node in frames[0].get("children", []) if node.get("nodeType") == "Source Code Reference"]
    source_frames = [source_frame(frame, workspace, test_lines) for frame in locations]
    require(re.match(r"(?:XCTAssert[A-Za-z]+|XCTFail)\(", source_frames[0]["frozen_source_text"]),
            "The primary XCTest location does not identify an explicit assertion")
    return {"method": method, "failure_text": message, "source_file": TEST_SOURCE,
            "source_frames": source_frames,
            "additional_failure_messages": [source_frame(node, workspace, test_lines) for node in reported if node is not corroborating[0]],
            "artifact_sha256": {name: sha256(body).hexdigest() for name, body in files.items()}}


def mutant_products(identifier):
    return "prd_" + sha256((identifier + "-confirm").encode("ascii")).hexdigest()[:20]


def observe_confirmation(row, raw, method, stock_methods, root, identifiers):
    observations = raw["confirmations"]
    require(len(observations) == 1, "Exactly one sealed assertion retest is required")
    confirmation = observations[0]
    named = [method + "()"]
    repeat = confirmation["run"]
    control = confirmation["baselineControl"]
    clean = control["run"]
    selected = control["selectedTests"]
    result = row["evidence"]["assertionKillConfirmation"]
    identifier = row["point"]["id"]
    mutated, repeat_method, _ = test_command(repeat, root, "repeat", identifier)
    control_path = Path(clean["command"]["arguments"][6])
    control_id = control_path.stem
    pristine, clean_method, _ = test_command(clean, root, "pristine", control_id)
    require(confirmation["kind"] == {"kill": {}} and confirmation["wasBatchAttributed"] is False
            and confirmation["originalFailingTests"] == named and failed_method(repeat, named) and repeat_method == method
            and mutated.name == mutant_products(identifier) and pristine.name not in {mutant_products(point) for point in identifiers}
            and control_id in identifiers and clean_method + "()" in selected and control["method"] == "unmutatedBuildProducts"
            and selected == raw["test"]["execution"]["selectedTests"]
            and named[0] in selected and selected == sorted(set(selected)) and all(name[:-2] in stock_methods and name.endswith("()") for name in selected)
            and clean["status"] == "passed" and type(clean["command"]["exitCode"]) is int and clean["command"]["exitCode"] == 0
            and all(type(clean["summary"][field]) is int for field in ("total", "passed", "failed")) and clean["summary"]["failed"] == 0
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
    project = Path(report["projectRoot"])
    identifiers = [point["id"] for point in plan["mutations"]]
    context = {"planID": plan["planID"], "workUnitID": sha256("\x1f".join([plan["planID"], *identifiers]).encode("ascii")).hexdigest()[:16]}
    rows = {}
    memo = {}
    for identifier, result in expected.items():
        entry = entries[identifier]
        body = sealed["observations/" + entry["file"]]
        observation = decode(body)
        require(digest(body) == entry["hash"] and observation["mutationID"] == identifier and observation["runID"] == manifest["runID"]
                and observation["planID"] == plan["planID"], "An assertion observation differs from its sealed record")
        raw = observation["observations"]
        mutation = observe_mutation(result, raw, files, baseline_hash, context)
        primary = observe_assertion(result, raw, archived["rows"][identifier], exports, stock, test_lines, decode, project)
        confirmation = observe_confirmation(result, raw, primary["method"], stock, project, identifiers)
        control = raw["confirmations"][0]["baselineControl"]
        require(memo.setdefault(tuple(control["selectedTests"]), control) == control,
                "Memoized pristine control differs for one exact selection")
        rows[identifier] = {"mutation": mutation, "sealed_observation_hash": entry["hash"], "primary_assertion": primary,
                            "confirmation": confirmation, "admitted": False}
    return {"plan_id": plan["planID"], "run_id": manifest["runID"], "frozen_revision": REVISION, "frozen_tree": TREE,
            "baseline_product_hash": baseline_hash, "test_source_hash": digest(files[TEST_SOURCE]), "assertion_count": len(rows),
            "distinct_pristine_control_selections": len(memo),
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
