"""Reconcile the five retained XCTest reports from one known-zero replay."""

import hashlib
import json
import re
import sys
from pathlib import Path


def load(path):
    return json.loads(path.read_bytes())


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def descendants(node, child_key="children"):
    yield node
    for child in node.get(child_key, []):
        yield from descendants(child, child_key)


def main(root):
    source = root / "Navigation"
    test_file = Path("NativeUITests/NavigationStudyUITests.swift")
    test_source = (source / test_file).read_text().splitlines()
    method = "testKnownZeroPickerShowsRecordedValue"
    start = next(index for index, line in enumerate(test_source) if f"func {method}()" in line)
    predicate = "explicitly recorded synthetic count of 0"
    caller = next(index + 1 for index in range(start, start + 12) if predicate in test_source[index])

    stock = load(root / "stock/primary.summary.json")
    assert (stock["passedTests"], stock["failedTests"], stock["totalTestCount"]) == (2, 0, 2)
    assert not stock["testFailures"] and not stock["skippedTests"]
    assert (root / "stock/primary.exit").read_text().strip() == "0"
    assert load(root / "stock/primary.detail.json")["testResult"] == "Passed"

    plan = load(root / "plan.json")
    reviewed = load(root / "reviewed-plan.json")
    assert len(plan["mutations"]) == 67 and not plan["skipped"]
    assert plan["mutations"] == reviewed["mutations"]
    points = {point["id"]: point for point in plan["mutations"]}
    findings = []
    for candidate in ("mut_3c3330c3b4cfe423", "mut_f3d452eac2dfb954"):
        output = root / candidate
        point = points[candidate]
        sandbox, = re.findall(r"^Sandbox: (.*) \(fresh\)$", (output / "splice.log").read_text(), re.M)
        sandbox = Path(sandbox).resolve(strict=True)
        assert sandbox.parent == (source / ".mutantkit/reproduce").resolve()
        assert sha256(sandbox / test_file) == sha256(source / test_file)
        original = (source / point["file"]).read_bytes()
        assert "sha256:" + sha256(source / point["file"]) == point["sourceFileHash"]
        start, end = (point["utf8Range"][name] for name in ("start", "end"))
        assert original[start:end] == point["originalText"].encode()
        expected = original[:start] + point["replacementText"].encode() + original[end:]
        assert (sandbox / point["file"]).read_bytes() == expected

        observations = []
        for run in ("primary", "repeat"):
            summary = load(output / f"{run}.summary.json")
            assert (summary["passedTests"], summary["failedTests"], summary["totalTestCount"]) == (0, 1, 1)
            assert len(summary["testFailures"]) == 1 and not summary["skippedTests"]
            assert (output / f"{run}.exit").read_text().strip() == "65"
            assert (output / f"{run}.products.jsonl").read_bytes() == (output / "products.jsonl").read_bytes()
            detail = load(output / f"{run}.detail.json")
            assert detail["testName"] == f"{method}()" and detail["testResult"] == "Failed"
            frames = [node for case in detail["testRuns"] for node in descendants(case)
                      if node.get("nodeType") == "Source Code Reference"]
            assertion, = [frame for frame in frames if frame["name"] == f"NavigationStudyUITests.{method}()"]
            location = assertion["sourceLocation"]
            assert Path(location["filePath"]).resolve() == sandbox / test_file
            assert location["lineNumber"] == caller
            activities = load(output / f"{run}.activities.json")
            assert activities["testIdentifier"] == detail["testIdentifier"]
            titles = [node["title"] for test_run in activities["testRuns"]
                      for activity in test_run["activities"]
                      for node in descendants(activity, "childActivities")]
            picker_tap = next(index for index, title in enumerate(titles)
                              if 'Tap "Explicit known zero" Button' in title)
            assert any(predicate in title for title in titles[picker_tap + 1:])
            observations.append({
                "run": run,
                "failed_assertion_line": caller,
                "summary_sha256": sha256(output / f"{run}.summary.json"),
                "detail_sha256": sha256(output / f"{run}.detail.json"),
                "activities_sha256": sha256(output / f"{run}.activities.json"),
            })
        findings.append({
            "id": candidate,
            "mutant_source_sha256": sha256(sandbox / point["file"]),
            "products_manifest_sha256": sha256(output / "products.jsonl"),
            "observations": observations,
        })

    return {
        "revision": (root / "revision.txt").read_text().strip(),
        "scope": "standalone native assertion replay",
        "phase_score": None,
        "inventory_matched": 67,
        "stock_tests_passed": 2,
        "same_assertion_primary_and_repeat": findings,
    }


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1]).resolve()), indent=2))
