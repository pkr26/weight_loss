"""Bind the fallback's reported assertion to the observed identity review failure."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import tarfile
from types import ModuleType
import zlib


IDENTIFIER = "mut_02753abeb94e1c22"
PROVENANCE = "bf1cb99776eb6873df4b25ed4a45b444ffbb4595ee4d795aeb3874e84c5cc1e0"
REPORT = "f1f2a9340530b9375a9e950396964426375d992ceb1ec0842257ac3ec7bd3822"
PLAN = "ecc12d2e9ea6d68456e8206f5abc797b218b3971af3b05dd99d958041ba20e5a"
BASELINE = "796e88588c151eb64c001697935dac68539d53891deb7ba567899fd1b487181e"
SEALED = "0101ea26cf695e8abe63757198d7c382557a7a0d533c6b4b389cf03057ff5f55"
EXPORTS = "c8e1ba274b709ef53cb67733f1ffb3fdaeb8b4c3898b6c507aa7b11d1be796c8"
FAILURE = "failed - Expected hittable identity review action: study.identity.confirm"
CLEANUP_FAILURE = "failed - Visible study-only receipt cleanup did not confirm reset"
FOLLOW_ON_ERROR = 'failed: caught error: "unavailable"'
CONTROL_PRODUCTS = "prd_402bf7ac4120860a4dcd"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    require(path.is_file() and path.resolve(strict=True) == path, f"Expected a direct evidence file at {path}")
    return path.read_bytes()


def pinned(path, expected):
    raw = read(path)
    require(sha256(raw).hexdigest() == expected, f"Archived input changed at {path.name}")
    return raw


def load_provenance(path):
    source = pinned(path, PROVENANCE)
    verifier = ModuleType("reviewed_native_provenance")
    exec(compile(source, str(path), "exec", dont_inherit=True), verifier.__dict__)
    return verifier


def selector_free_command(provenance, run, project, identifier, workspace_kind):
    command = run["command"]
    workspace = Path(command["workingDirectory"])
    args = command["arguments"]
    require(workspace_kind in {"primary", "product"}
            and len(args) == 9 and project.is_absolute() and ".." not in project.parts
            and workspace.is_absolute() and ".." not in workspace.parts
            and str(workspace) == command["workingDirectory"]
            and re.fullmatch(r"sbx_[0-9a-f]{20}" if workspace_kind == "primary" else r"prd_[0-9a-f]{20}", workspace.name)
            and workspace.parent == project / ".mutantkit" / "sandboxes"
            and command["executable"] == "/usr/bin/xcodebuild" and command["environmentOverrides"] == {},
            "Whole-suite XCTest command context differs")
    products = workspace / ".mutantkit/DerivedData/Build/Products" if workspace_kind == "primary" else workspace
    bundle = workspace / ".mutantkit" / "Results" / f"{identifier}.xcresult"
    destination = provenance.SIMULATOR.fullmatch(args[4])
    require(destination is not None and args == [
        "test-without-building", "-xctestrun", str(products / provenance.XCTESTRUN),
        "-destination", args[4], "-resultBundlePath", str(bundle), "-collect-test-diagnostics", "never"
    ] and run["resultArtifactPath"] in {bundle.as_uri(), bundle.as_uri() + "/"},
            "Whole-suite XCTest command, destination or result path differs")
    return workspace, destination[1]


def test_counts(run, names):
    summary = run["summary"]
    fields = (summary["total"], summary["passed"], summary["failed"], run["command"]["exitCode"])
    return (all(type(field) is int for field in fields) and fields ==
            (29, 29 - len(names), len(names), 65 if names else 0)
            and run["status"] == ("failed" if names else "passed")
            and run["isBatchAttributedTimeout"] is False and summary["failingTests"] == names)


def confirmation(provenance, row, raw, project, names, identifiers):
    item, = raw["confirmations"]
    repeat = item["run"]
    control = item["baselineControl"]
    clean = control["run"]
    _, primary_device = selector_free_command(provenance, raw["test"]["run"], project, IDENTIFIER, "primary")
    repeated_path, repeated_device = selector_free_command(provenance, repeat, project, IDENTIFIER, "product")
    clean_id = Path(clean["command"]["arguments"][6]).stem
    control_path, clean_device = selector_free_command(provenance, clean, project, clean_id, "product")
    require(item["kind"] == {"kill": {}} and item["wasBatchAttributed"] is False
            and item["originalFailingTests"] == names and test_counts(repeat, names) and test_counts(clean, [])
            and row["testSummary"] == repeat["summary"]
            and repeated_path.name == provenance.mutant_products(IDENTIFIER)
            and repeated_device == clean_device == primary_device
            and clean_id == IDENTIFIER and control_path.name == CONTROL_PRODUCTS
            and control_path.name not in {provenance.mutant_products(identifier) for identifier in identifiers}
            and control["method"] == "unmutatedBuildProducts" and control["selectedTests"] == [],
            "Named retest and whole-suite pristine control differ")
    require(row["evidence"]["assertionKillConfirmation"] == {
        "confirmingFailingTests": names, "confirmingStatus": "failed", "disposition": "confirmed",
        "method": "retestOfBuiltMutant", "primaryFailingTests": names,
        "control": {"failingTests": [], "method": "unmutatedBuildProducts",
                    "runStatus": "passed", "status": "passedOnBaseline"},
    }, "Report confirmation differs from the sealed observations")
    return {"storage": "sealed_typed_observations", "repeat_failing_methods": names,
            "pristine_control_passes": 29, "repeat_destination": repeated_device, "control_destination": clean_device,
            "repeat_test_duration_seconds": repeat["summary"]["durationSeconds"],
            "repeat_declared_bundle": repeat["resultArtifactPath"], "control_declared_bundle": clean["resultArtifactPath"]}


def expected_traces(test_lines, method):
    method_start = test_lines.index(f"    func {method}() throws {{")
    method_end = test_lines.index("    }", method_start)
    body = test_lines[method_start:method_end]
    reset_line = method_start + body.index("        try resetStudy(app)") + 1
    defer_line = method_start + body.index("        defer { finishStudy(app) }") + 1
    caller = f"NavigationStudyUITests.{method}()"
    cleanup = "$defer #1 () in " + caller
    tap = "NavigationStudyUITests.tapIdentityAction(_:in:)"
    reset = "NavigationStudyUITests.resetStudy(_:)"
    finish = "NavigationStudyUITests.finishStudy(_:)"
    return [
        [(953, FAILURE), (953, tap), (873, reset), (reset_line, caller)],
        [(953, FAILURE), (953, tap), (873, reset), (891, finish), (defer_line, cleanup)],
        [(892, CLEANUP_FAILURE), (892, finish), (defer_line, cleanup)],
        [(954, FOLLOW_ON_ERROR), (954, tap), (873, reset), (891, finish), (defer_line, cleanup)],
    ]


def assertions(provenance, exports, row, workspace, device, stock, test_lines, primary_duration):
    prefix = IDENTIFIER + "/"
    index = json.loads(exports["review-index.json"])
    summary = json.loads(exports[prefix + "summary.json"])
    tests = json.loads(exports[prefix + "tests.json"])
    details = {f"test-details-{case}.json": exports[prefix + f"test-details-{case}.json"] for case in range(1, 15)}
    require(set(exports) == {"review-index.json", prefix + "summary.json", prefix + "tests.json"} |
            {prefix + path for path in details}
            and index["exported"] == 1 and index["unavailable"] == 0 and index["phase_score"] is None
            and index["rows"].keys() == {IDENTIFIER} and not index["rows"][IDENTIFIER]["admitted"],
            "Assertion export inventory or disposition differs")
    index_row = index["rows"][IDENTIFIER]
    evidence = row["evidence"]
    counts = tuple(summary[key] for key in ("totalTestCount", "passedTests", "failedTests", "skippedTests"))
    require(all(type(count) is int for count in counts) and counts == (29, 15, 14, 0)
            and summary["result"] == "Failed" and summary["runtimeWarnings"] == []
            and abs(summary["finishTime"] - summary["startTime"] - primary_duration) <= 0.001
            and [record["device"]["deviceId"] for record in summary["devicesAndConfigurations"]] == [device]
            and index_row["summary_sha256"] == sha256(exports[prefix + "summary.json"]).hexdigest()
            and index_row["archive_path"] == evidence["resultArtifact"] and index_row["review_questions"] == []
            and index_row["engine_failing_tests"] == row["testSummary"]["failingTests"]
            and index_row["assertion_attribution"] == evidence["assertionKillAttribution"]
            and all(index_row[key] == evidence[field] for key, field in (
                ("source_before_hash", "sourceBeforeHash"), ("source_after_hash", "sourceAfterHash"),
                ("build_product_hash", "buildProductHash"),
            )), "Primary XCTest summary differs")
    methods = {provenance.TEST_URL + method for method in stock}
    cases = [node for node in provenance.nodes(tests) if node.get("nodeType") == "Test Case"]
    listed = {node["nodeIdentifierURL"]: node for node in cases}
    failed_rows = summary["testFailures"]
    failed_urls = {record["testIdentifierURL"] for record in failed_rows}
    require(len(cases) == len(listed) == 29 and listed.keys() == methods
            and len(failed_rows) == len(failed_urls) == len(details)
            and failed_urls == {provenance.TEST_URL + method[:-2] for method in row["testSummary"]["failingTests"]}
            and all(record["failureText"] == FAILURE for record in failed_rows)
            and {url: node["result"] for url, node in listed.items()} ==
                {url: ("Failed" if url in failed_urls else "Passed") for url in methods}
            and index_row["xcresult_failures"] == {url: [FAILURE] for url in failed_urls},
            "Whole-suite XCTest roster or reported failure differs")
    observed = {}
    for path, content in details.items():
        result = json.loads(content)
        url = result["testIdentifierURL"]
        method = url.removeprefix(provenance.TEST_URL).rsplit("/", 1)[-1]
        short_identifier = "NavigationStudyUITests/" + method + "()"
        require(url in failed_urls and url not in observed and result["testResult"] == "Failed"
                and result["testName"] == listed[url]["name"] == method + "()"
                and result["testIdentifier"] == listed[url]["nodeIdentifier"] == short_identifier
                and [device_info["deviceId"] for device_info in result["devices"]] == [device],
                "A failed method detail does not correspond to the primary suite")
        failures = [node for node in provenance.nodes(result) if node.get("nodeType") == "Test Case Run"
                    and node.get("result") == "Failed" and node.get("sourceLocation")]
        messages = [node for node in provenance.nodes(listed[url]) if node.get("nodeType") == "Failure Message"]
        require(Counter(map(provenance.failure_site, failures)) == Counter(map(provenance.failure_site, messages))
                and Counter(node["name"] for node in failures) ==
                    Counter({FAILURE: 2, CLEANUP_FAILURE: 1, FOLLOW_ON_ERROR: 1}),
                "XCTest failure records disagree")
        frame_groups = []
        for failure in failures:
            frames = [provenance.source_frame(node, workspace, test_lines) for node in
                      [failure] + [child for child in failure["children"] if child["nodeType"] == "Source Code Reference"]]
            frame_groups.append(frames)
        expected = expected_traces(test_lines, method)
        actual = [[(frame["line"], frame["name"]) for frame in frames] for frames in frame_groups]
        require(Counter(map(tuple, actual)) == Counter(map(tuple, expected)),
                "The direct, cleanup and follow-on XCTest source traces differ")
        direct = [frames for frames in frame_groups
                  if [(frame["line"], frame["name"]) for frame in frames] == expected[0]]
        direct_assertion, = direct
        require(direct_assertion[-1]["frozen_source_text"] == "try resetStudy(app)",
                "The direct failed test frame is not the study reset action")
        observed[url] = {"detail_sha256": sha256(content).hexdigest(), "direct_failure_trace": direct_assertion,
                         "all_failure_traces": frame_groups}
    require(observed.keys() == failed_urls, "The fourteen primary method details are incomplete")
    return observed


def verify(repository, evidence):
    provenance = load_provenance(evidence / "P0-05-native-assertion-provenance" / "verify.py")
    terminal = evidence / "P0-05-native-full-suite-fallback" / "terminal"
    report = json.loads(pinned(terminal / "results.json", REPORT))
    plan = json.loads(pinned(terminal / "plan.json", PLAN))
    baseline = json.loads(pinned(terminal / "baseline-binding.json", BASELINE))
    sealed = provenance.read_archive(terminal / "sealed-observations.tar.gz", SEALED, read)
    exports = provenance.read_archive(terminal / "assertion-exports.tar.gz", EXPORTS, read)
    files = provenance.frozen_files(repository, plan)
    manifest = json.loads(sealed["manifest.json"])
    entry, = (record for record in manifest["entries"] if record["mutationID"] == IDENTIFIER)
    raw = sealed["observations/" + entry["file"]]
    item = json.loads(raw)
    row, = (result for result in report["results"] if result["outcome"] == "killedByAssertion")
    point, = (candidate for candidate in plan["mutations"] if candidate["id"] == IDENTIFIER)
    require(provenance.digest(raw) == entry["hash"]
            and provenance.digest(sealed["manifest.json"]) == report["evidenceArchive"]["manifestHash"]
            and item["runID"] == manifest["runID"] == report["evidenceArchive"]["runID"] == baseline["run_id"]
            and item["planID"] == manifest["planID"] == plan["planID"] == baseline["plan_id"]
            and point == row["point"] and row["origin"] == "fresh"
            and item["mutationID"] == point["id"] == IDENTIFIER, "The single sealed claim identity differs")
    stock = set(baseline["passed_method_ids"])
    require(baseline["baseline_bound"] is True and len(stock) == len(baseline["passed_method_ids"]) == 29
            and baseline["product_digest"] == report["baseline"]["buildProductHash"]
            and baseline["admitted_mutant_outcomes"] == 0 and baseline["phase_score"] is None,
            "The bound pristine product or stock test roster differs")
    raw = item["observations"]
    mutation = provenance.observe_mutation(row, raw, files, baseline["product_digest"],
                                           {"planID": plan["planID"], "workUnitID": baseline["work_unit_id"]})
    require(point["enclosingDeclaration"]["path"] == ["StudySession", "requestIdentityClear()"]
            and mutation["original"] == "true" and mutation["replacement"] == "false",
            "The behavioral source subject differs")
    project = Path(report["projectRoot"])
    primary = raw["test"]["run"]
    workspace, device = selector_free_command(provenance, primary, project, IDENTIFIER, "primary")
    names = row["testSummary"]["failingTests"]
    require(len(names) == len(set(names)) == 14 and all(method.endswith("()") and method[:-2] in stock for method in names)
            and test_counts(primary, names)
            and primary["command"] == row["evidence"]["testCommand"] ==
                raw["sourceApplication"]["applied"]["_0"]["testCommand"]
            and str(workspace) == row["evidence"]["buildCommand"]["workingDirectory"]
            and raw["test"]["execution"] == {"attribution": "standalone", "selection": "wholeSuite", "selectedTests": []}
            and row["evidence"]["assertionKillAttribution"] == {
                "attribution": "standalone", "disposition": "wholeSuiteRan", "failingTests": names, "unmatchedFailingTests": []
            }, "The primary whole-suite execution differs")
    primary_duration = primary["summary"]["durationSeconds"]
    methods = assertions(provenance, exports, row, workspace, device, stock,
                         files[provenance.TEST_SOURCE].decode().splitlines(), primary_duration)
    retest = confirmation(provenance, row, raw, project, names, [candidate["id"] for candidate in plan["mutations"]])
    references = {}
    for path, line_numbers in (
        (point["file"], (39, 40, 228, 229, 236, 237, 312, 313)),
        (provenance.TEST_SOURCE, (872, 873, 947, 948, 949, 953, 960, 961, 962, 963, 964)),
    ):
        lines = files[path].decode().splitlines()
        references[path] = [{"line": line, "text": lines[line - 1].strip()} for line in line_numbers]
    return {"frozen_revision": provenance.REVISION, "frozen_tree": provenance.TREE, "plan_id": plan["planID"],
            "run_id": item["runID"], "id": IDENTIFIER, "source_mutation": mutation,
            "frozen_test_source_hash": provenance.digest(files[provenance.TEST_SOURCE]),
            "causal_source_references": references,
            "sealed_observation_hash": entry["hash"], "primary_test_duration_seconds": primary_duration,
            "primary_method_observations": methods,
            "confirmation": retest, "bound_stock_passes": len(stock),
            "admitted_mutant_outcomes": 0, "phase_score": None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = verify(args.repository.resolve(strict=True), Path(__file__).resolve().parents[1])
        print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
    except (OSError, EOFError, KeyError, IndexError, TypeError, AttributeError, ValueError, RecursionError,
            subprocess.SubprocessError, tarfile.TarError, zlib.error) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
