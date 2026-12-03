#!/usr/bin/python3
"""Independently verify the raw known-zero direct replay outputs."""
import hashlib
import json
import os
import re
from pathlib import Path
import subprocess
import sys

FOCUS = "testKnownZeroPickerShowsRecordedValue"
REGRESSION = "testDataStatusSeparatesMissingZeroQueueAndAcknowledgment"
IDS = ("mut_3c3330c3b4cfe423", "mut_f3d452eac2dfb954")
TEST_PATH = "NativeUITests/NavigationStudyUITests.swift"
PICKER_LABEL = "Explicit known zero"
EXPECTED_LABEL = "explicitly recorded synthetic count of 0"


def output(*command):
    return subprocess.check_output(command)


def xcresult(result, command, *options):
    return json.loads(output(
        "xcrun", "xcresulttool", "get", "test-results", command,
        "--path", str(result), *options,
    ))


def all_nodes(nodes, child_key="children"):
    for node in nodes:
        yield node
        yield from all_nodes(node.get(child_key, []), child_key)


def product_manifest(root):
    entries = []
    for item in sorted(root.rglob("*")):
        relative = str(item.relative_to(root))
        if item.is_symlink():
            entries.append([relative, "link", str(item.readlink())])
        elif item.is_file():
            entries.append([relative, "file", hashlib.sha256(item.read_bytes()).hexdigest()])
    return entries


def file_digest(root):
    return hashlib.sha256(
        json.dumps(product_manifest(root), separators=(",", ":")).encode()
    ).hexdigest()


def check_bundle(directory, run, method_lines, stock, device, stock_regression=True):
    result = directory / f"{run}.xcresult"
    summary = xcresult(result, "summary")
    tests = xcresult(result, "tests")
    suites = list(all_nodes(tests["testNodes"]))
    test_cases = [node for node in suites if node.get("nodeType") == "Test Case"]
    expected_names = {FOCUS, REGRESSION} if stock and stock_regression else {FOCUS}
    names = {node["name"].rstrip("()") for node in test_cases}
    assert len(test_cases) == len(expected_names) and names == expected_names, test_cases
    assert summary["totalTestCount"] == len(expected_names), summary
    assert summary["passedTests"] == (len(expected_names) if stock else 0), summary
    assert summary["failedTests"] == (0 if stock else 1), summary
    expected_status = "Passed" if stock else "Failed"
    assert {node["result"] for node in test_cases} == {expected_status}, test_cases
    assert int((directory / f"{run}.exit").read_text()) == (0 if stock else 65)
    focus = next(node for node in test_cases if node["name"].rstrip("()") == FOCUS)
    focus_id = focus["nodeIdentifierURL"]
    detail = xcresult(result, "test-details", "--test-id", focus_id)
    activities = xcresult(result, "activities", "--test-id", focus_id)
    assert detail["testResult"] == expected_status and detail["testName"].rstrip("()") == FOCUS
    assert len(detail["devices"]) == 1 and detail["devices"][0]["deviceId"] == device
    assert detail["devices"][0]["modelName"] == "iPhone 17e"
    assert detail["devices"][0]["osBuildNumber"] == "24B8117"
    assert len(activities["testRuns"]) == 1
    activity_nodes = list(all_nodes(activities["testRuns"][0]["activities"], "childActivities"))
    titles = [node["title"] for node in activity_nodes]
    matching_taps = [title for title in titles if "Tap" in title and PICKER_LABEL in title]
    assert matching_taps, [title for title in titles if PICKER_LABEL in title]
    test_failures = []
    if not stock:
        for node in all_nodes(detail["testRuns"]):
            title = node.get("name", "")
            if "XCTAssert" in title or title.startswith("failed - "):
                test_failures.append(node)
        assert len(test_failures) == 1, test_failures
        actual = test_failures[0]
        assert actual["name"].startswith("XCTAssertEqual failed: "), actual
        assert "XCTWaiterResult" in actual["name"], actual
        assert Path(actual["sourceLocation"]["filePath"]).name == Path(TEST_PATH).name
        assert actual["sourceLocation"]["lineNumber"] == method_lines["helper"], actual
        frames = actual["children"]
        assert any(
            FOCUS in frame["name"] and
            frame["sourceLocation"]["lineNumber"] == method_lines["caller"]
            for frame in frames
        ), actual
        assert not any("selectMenu" in frame["name"] for frame in frames), actual
        assert not any("Pending" in title and "Tap" in title for title in titles), titles
    expected_predicate = [title for title in titles if EXPECTED_LABEL in title]
    assert expected_predicate, titles
    assert titles.index(matching_taps[0]) < titles.index(expected_predicate[0])
    return {
        "run": run,
        "tests": sorted(names),
        "status": expected_status,
        "raw_bundle_digest": file_digest(result),
        "picker_activities": matching_taps,
        "expected_label_activities": expected_predicate,
        "failures": [
            {"assertion": node["name"], "frames": node["children"],
             "source": node["sourceLocation"]}
            for node in test_failures
        ],
    }


def check_init_failure(directory, run, device):
    result = directory / f"{run}.ax-init-timeout.xcresult"
    summary = xcresult(result, "summary")
    tests = xcresult(result, "tests")
    cases = [
        node for node in all_nodes(tests["testNodes"])
        if node.get("nodeType") == "Test Case"
    ]
    assert not any(node["name"].rstrip("()") in (FOCUS, REGRESSION) for node in cases)
    failure, = summary["testFailures"]
    assert summary["result"] == "Failed" and summary["passedTests"] == 0
    assert "The test runner failed to initialize for UI testing." in failure["failureText"]
    assert "Timed out waiting for AX loaded notification" in failure["failureText"]
    assert "NavigationStudyUITests-Runner" in failure["testName"]
    assert summary["devicesAndConfigurations"][0]["device"]["deviceId"] == device
    assert int((directory / f"{run}.ax-init-timeout.exit").read_text()) == 65
    return {
        "run": run,
        "status": "infrastructure_failure",
        "assertion_evidence": False,
        "failure": failure["failureText"],
        "raw_bundle_digest": file_digest(result),
    }


def main():
    root = Path(sys.argv[1]).resolve()
    repo = Path(sys.argv[2]).resolve()
    exact_revision = sys.argv[3]
    assert (root / "revision.txt").read_text().strip() == exact_revision
    assert output("git", "-C", str(repo), "rev-parse", "HEAD").decode().strip() == exact_revision
    assert (root / "xcode-version.txt").read_text().strip() == "Xcode 27.2\nBuild version 27B52"
    device = (root / "device.txt").read_text().strip()
    plan = json.loads((root / "plan.json").read_bytes())
    reviewed = json.loads(output(
        "git", "-C", str(repo), "show",
        f"{exact_revision}:evidence/P0-05-refreshed-native-inventory/plan.json",
    ))
    assert len(plan["mutations"]) == 67 and not plan["skipped"]
    assert plan["mutations"] == reviewed["mutations"]
    assert plan["sourceFileHashes"] == reviewed["sourceFileHashes"]
    candidates = {candidate["id"]: candidate for candidate in plan["mutations"]}
    tracked = output(
        "git", "-C", str(repo), "ls-tree", "-r", "--name-only", "-z",
        f"{exact_revision}:Prototypes/Navigation",
    ).decode().split("\0")[:-1]
    stock = root / "Navigation"
    test_source = (stock / TEST_PATH).read_text().splitlines()
    focused = next(i for i, line in enumerate(test_source) if f"func {FOCUS}" in line)
    helper = next(i for i, line in enumerate(test_source) if "private func expectLabel(" in line)
    method_lines = {
        "caller": next(i + 1 for i in range(focused, focused + 12)
                       if EXPECTED_LABEL in test_source[i]),
        "helper": next(i + 1 for i in range(helper, helper + 8)
                       if "XCTAssertEqual(XCTWaiter.wait" in test_source[i]),
    }
    for relative in tracked:
        committed = output(
            "git", "-C", str(repo), "show", f"{exact_revision}:Prototypes/Navigation/{relative}",
        )
        assert (stock / relative).read_bytes() == committed, relative
    report = {"revision": exact_revision, "inventory_count": 67, "assertion_lines": method_lines,
              "stock_files_checked": len(tracked), "variants": []}
    for key in ("stock", *IDS):
        directory = root / key
        runs = ("primary",) if key == "stock" else ("primary", "repeat")
        source_splice = None
        if key != "stock":
            logged = (directory / "splice.log").read_text()
            sandbox = Path(re.search(r"^Sandbox: (.*) \(fresh\)$", logged, re.M)[1])
            assert sandbox.resolve().is_relative_to(stock / ".mutantkit" / "reproduce")
            candidate = candidates[key]
            target = candidate["file"]
            source_bytes = (stock / target).read_bytes()
            actual_digest = "sha256:" + hashlib.sha256(source_bytes).hexdigest()
            assert actual_digest == candidate["sourceFileHash"]
            start = candidate["utf8Range"]["start"]
            end = candidate["utf8Range"]["end"]
            prior = candidate["originalText"].encode()
            replacement = candidate["replacementText"].encode()
            assert source_bytes[start:end] == prior
            expected = source_bytes[:start] + replacement + source_bytes[end:]
            for relative in tracked:
                want = expected if relative == target else (stock / relative).read_bytes()
                assert (sandbox / relative).read_bytes() == want, (key, relative)
            source_splice = {"file": target, "line": candidate["line"], "range": [start, end],
                             "before": prior.decode(), "after": replacement.decode()}
        products = directory / "build" / "Build" / "Products"
        current_manifest = product_manifest(products)
        captured_manifest = [json.loads(line) for line in (directory / "products.jsonl").read_text().splitlines()]
        assert current_manifest == captured_manifest and current_manifest
        assert len(list(products.glob("*.xctestrun"))) == 1
        assert "** TEST BUILD SUCCEEDED **" in (directory / "build.log").read_text()
        variant = {"variant": key, "splice": source_splice, "product_entries": len(captured_manifest),
                   "product_digest": file_digest(products), "runs": []}
        for run in runs:
            if (directory / f"{run}.ax-init-timeout.xcresult").exists():
                variant.setdefault("infrastructure_attempts", []).append(
                    check_init_failure(directory, run, device),
                )
            log = (directory / f"{run}.log").read_text()
            assert "test-without-building" in log and "build-for-testing" not in log
            post_manifest = [json.loads(line) for line in (directory / f"{run}.products.jsonl").read_text().splitlines()]
            assert post_manifest == current_manifest, (key, run)
            observation = check_bundle(directory, run, method_lines, key == "stock", device)
            if key != "stock":
                failure, = observation["failures"]
                assert Path(failure["source"]["filePath"]).resolve() == sandbox.resolve() / TEST_PATH
            variant["runs"].append(observation)
        report["variants"].append(variant)
    digests = {run["raw_bundle_digest"] for variant in report["variants"] for run in variant["runs"]}
    assert len(digests) == 5, digests
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
