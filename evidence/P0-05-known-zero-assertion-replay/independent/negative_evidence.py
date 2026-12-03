#!/usr/bin/python3
import copy
import json
from pathlib import Path
import sys
from unittest.mock import patch

import classify


root = Path(sys.argv[1])
first_mutant = root / classify.IDS[0]
device = (root / "device.txt").read_text().strip()
report = json.loads(Path(sys.argv[2]).read_text())
lines = report["assertion_lines"]
original = classify.xcresult
raw = first_mutant / "primary.xcresult"
control = classify.check_bundle(first_mutant, "primary", lines, False, device)
assert control["status"] == "Failed"


def change_site(details):
    targets = [node for node in classify.all_nodes(details["testRuns"])
               if node.get("name", "").startswith("XCTAssertEqual failed")]
    target, = targets
    frames = [frame for frame in target["children"] if classify.FOCUS in frame["name"]]
    frame, = frames
    frame["sourceLocation"]["lineNumber"] += 1


def drop_picker(activities):
    def remove(nodes):
        return [item for item in nodes if not (
            "Tap" in item["title"] and classify.PICKER_LABEL in item["title"]
        )]

    run, = activities["testRuns"]
    run["activities"] = remove(run["activities"])
    for node in classify.all_nodes(run["activities"], "childActivities"):
        node["childActivities"] = remove(node.get("childActivities", []))


def add_second_failure(details):
    targets = [node for node in classify.all_nodes(details["testRuns"])
               if node.get("name", "").startswith("XCTAssertEqual failed")]
    target, = targets
    different = dict(target, name="failed - unrelated subsequent picker")
    details["testRuns"].append(different)


def wrongly_label_as_passed(summary):
    summary["passedTests"] = 1
    summary["failedTests"] = 0


cases = [
    ("wrong assertion caller line", "test-details", change_site),
    ("missing known-zero picker tap", "activities", drop_picker),
    ("unrelated second failure", "test-details", add_second_failure),
    ("summary wrong verdict", "summary", wrongly_label_as_passed),
]
for description, affected, mutate in cases:
    def probe(result, command, *args):
        contents = original(result, command, *args)
        if result == raw and command == affected:
            contents = copy.deepcopy(contents)
            mutate(contents)
        return contents
    rejected = False
    with patch.object(classify, "xcresult", new=probe):
        try:
            classify.check_bundle(first_mutant, "primary", lines, False, device)
        except AssertionError:
            rejected = True
    assert rejected, description
    print("rejected:", description)
