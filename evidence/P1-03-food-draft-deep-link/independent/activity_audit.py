"""Independently reconcile four native Food deep-link result activity chains."""
import json
import subprocess
import sys
from pathlib import Path

BUNDLE = Path(sys.argv[1])
FOOD = "Opening default application for URL dev.local.fastingapp://open/food-draft"


def run(kind, *args):
    result = subprocess.check_output(["xcrun", "xcresulttool", "get", "test-results", kind,
                                      "--path", str(BUNDLE), *args])
    return json.loads(result)


def traverse(nodes):
    for node in nodes:
        yield node
        yield from traverse(node.get("children", []))


def verify_sequence(titles, checks):
    progress = iter(enumerate(titles))
    for label, match in checks:
        position = next((idx for idx, title in progress if match(title)), None)
        assert position is not None, (label, titles)


def prefix(token):
    return (token, lambda title: title.startswith(token))


def exact(token):
    return (token, lambda title: title == token)


def contains(token):
    return (token, lambda title: token in title)


cases = {
    "testColdFoodLinkPresentsDraftAfterGuestWelcome": [
        prefix("Terminate dev.local.FastingApp:"),
        exact(FOOD),
        contains('"welcome.continueAsGuest" Button to exist'),
        prefix('Tap "welcome.continueAsGuest" Button'),
        contains('"logging.food.note" Any to exist'),
        prefix('Tap "logging.food.keep" Button'),
        contains('"Today" NavigationBar to exist'),
    ],
    "testFoodLinkUsesOpenChooserAndRejectsQueryInput": [
        prefix('Tap "logging.add" Button'),
        contains('"logging.food" Button to exist'),
        exact(FOOD + "?note=synthetic"),
        prefix('Waiting 2.0s for "logging.food.note"'),
        exact(FOOD),
        prefix('Tap "logging.food.note"'),
        prefix('Tap "logging.food.discard" Button'),
        contains('"Discard draft?" Alert to exist'),
        exact(FOOD),
        exact(FOOD),
        contains('"Discard draft?" Alert to exist'),
        prefix('Tap "Cancel" Button'),
        prefix('Tap "logging.food.keep" Button'),
        contains('"logging.food.note" TextField to not exist'),
        prefix('Waiting 2.0s for "logging.food.note"'),
    ],
    "testSharedFoodDraftPreservesTabAndStackAcrossBothEntryPoints": [
        prefix('Tap "settings.open" Button'),
        prefix('Tap "Explore" Button'),
        prefix('Tap "logging.add" Button'),
        prefix('Tap "logging.food" Button'),
        prefix('Tap "logging.food.keep" Button'),
        prefix('Tap "Today" Button'),
        prefix('Tap "logging.todayFood" Button'),
        prefix('Tap "logging.food.discard" Button'),
        prefix('Tap "Discard" Button'),
        prefix('Tap "logging.todayFood" Button'),
        prefix('Tap "logging.food.keep" Button'),
        prefix('Tap "Me" Button'),
        contains('"Settings" NavigationBar to exist'),
    ],
    "testWarmFoodLinkKeepsDraftAndReturnsToSettings": [
        prefix('Tap "Me" Button'),
        prefix('Tap "settings.open" Button'),
        contains('"Settings" NavigationBar to exist'),
        exact(FOOD),
        prefix('Tap "logging.food.note"'),
        prefix('Type '),
        prefix('Tap "logging.food.keep" Button'),
        contains('"Settings" NavigationBar to exist'),
        exact(FOOD),
        prefix('Tap "logging.food.keep" Button'),
        contains('"Settings" NavigationBar to exist'),
    ],
}
test_nodes = run("tests")
observed = {
    row["name"].removesuffix("()"): row["nodeIdentifierURL"]
    for row in traverse(test_nodes["testNodes"]) if row["nodeType"] == "Test Case"
}
assert set(observed) == set(cases), (observed, list(cases))
report = {}
for name, identifier in sorted(observed.items()):
    info = run("test-details", "--test-id", identifier)
    activities = run("activities", "--test-id", identifier)
    assert info["testResult"] == "Passed"
    test_run, = activities["testRuns"]
    titles = [activity["title"] for activity in test_run["activities"]]
    verify_sequence(titles, cases[name])
    matched = [title for title in titles if title.startswith(FOOD)]
    report[name] = {"result": info["testResult"], "url_open_events": len(matched),
                    "matched_action_chain": [label for label, _ in cases[name]]}
assert [report[name]["url_open_events"] for name in cases] == [1, 4, 0, 2]
print(json.dumps(report, indent=2))
