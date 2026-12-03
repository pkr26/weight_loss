import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

root = Path(sys.argv[1])
source = root / "tree"
fixture = root / "fixture-final"
fixture.mkdir()
for relative in ("Makefile", "scripts/report_release_evidence.py"):
    copy = fixture / relative
    copy.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source / relative, copy)
(fixture / "docs").mkdir()
(fixture / "receipts").mkdir()

actor = "/root/independent-fixture"
stable_revision = "3" * 40
other_revision = "5" * 40
review_good = {"reviewer": actor, "revision": stable_revision, "verdict": "GREEN"}
test_good = {"tester": "/root/different-fixture", "revision": stable_revision, "verdict": "GREEN"}
review_text = json.dumps(review_good)
test_text = json.dumps(test_good)
outside = root / "outside-final.receipt.json"
outside.write_text(test_text)
tests = {
    "equal-reviewer-tester": (review_text, json.dumps({**test_good, "tester": " " + actor + "\t"}),
                              "Code review and independent testing require distinct actors."),
    "different-full-revision": (review_text, json.dumps({**test_good, "revision": other_revision}),
                                "Review and test require the same full revision."),
    "symlink-escape": (review_text, outside, "Receipt path leaves the repository."),
    "malformed-json": (review_text, '{"tester":', "Structured receipt cannot be read."),
    "malformed-utf8": (review_text, b'{"tester":"\xcb"}', "Structured receipt cannot be read."),
    "duplicate-revision": (review_text, test_text.replace(
        f'"revision": "{stable_revision}"', f'"revision": "{other_revision}", "revision": "{stable_revision}"'), "Duplicate JSON member."),
    "duplicate-escaped-verdict": (review_text, test_text.replace(
        '"verdict": "GREEN"', r'"ver\u0064ict": "RED", "verdict": "GREEN"'), "Duplicate JSON member."),
    "nested-duplicate-member": (review_text, test_text[:-1] + ', "notes":{"first":0,"first":1}}', "Duplicate JSON member."),
    "modern-with-partial": (review_text, json.dumps({"verdict": "GREEN", "revision": stable_revision}),
                            "Structured review and test receipts are incomplete."),
    "modern-with-non-object": (review_text, json.dumps([test_good]), "Structured review and test receipts are incomplete."),
    "modern-role-on-wrong-side": (json.dumps({"tester": actor, "revision": stable_revision, "verdict": "GREEN"}),
                                  test_text, "Structured review and test receipts are incomplete."),
    "historical-manual": (json.dumps({"agent": "legacy-review", "revision": stable_revision, "verdict": "GREEN"}),
                          json.dumps({"agent": "legacy-test", "revision": stable_revision, "verdict": "GREEN"}), None),
}
phases = [f"P{i}" for i in range(11)]
status = {"phase_gates": [{"phase_id": phase, "state": "blocked"} for phase in phases]}


def write(relative, data):
    (fixture / relative).write_text(json.dumps(data))


def snapshot():
    entries = {}
    for entry in sorted(fixture.rglob("*")):
        if entry.is_symlink():
            entries[str(entry.relative_to(fixture))] = ("link", os.readlink(entry), entry.lstat().st_mtime_ns)
        elif entry.is_file():
            entries[str(entry.relative_to(fixture))] = ("file", hashlib.sha256(entry.read_bytes()).hexdigest(),
                                                        entry.stat().st_mtime_ns)
    entries["external_synthetic_receipt"] = (
        "file", hashlib.sha256(outside.read_bytes()).hexdigest(), outside.stat().st_mtime_ns)
    return entries


components = []
for key, (review_raw, test_raw, diagnostic) in tests.items():
    review, test = f"receipts/{key}.review.json", f"receipts/{key}.test.json"
    (fixture / review).write_text(review_raw)
    if isinstance(test_raw, Path):
        (fixture / test).symlink_to(test_raw)
    elif isinstance(test_raw, bytes):
        (fixture / test).write_bytes(test_raw)
    else:
        (fixture / test).write_text(test_raw)
    components.append({"task_id": key, "state": "verified", "review_evidence": review, "test_evidence": test})

write("docs/status.json", status)
write("docs/backlog.json", {
    "requirements": [{"priority": "must", "verification": {"state": "planned"}}],
    "work_packages": [{"id": "P10-01", "component_reviews": components}, {"id": "P10-03", "state": "planned"}],
})

profile = "(version 1)(allow default)(deny network*)(deny file-write*)"
commands = {
    "script": ["/usr/bin/python3", "-I", "-B", "scripts/report_release_evidence.py"],
    "make": ["/usr/bin/make", "-s", "release-evidence"],
}
original = snapshot()
expected = {key: values[2] for key, values in tests.items() if values[2] is not None}
for name, command in commands.items():
    result = subprocess.run(["/usr/bin/sandbox-exec", "-p", profile, *command], cwd=fixture,
                            capture_output=True, text=True, check=False)
    assert snapshot() == original
    (root / f"final-adversarial-{name}.stdout").write_text(result.stdout)
    (root / f"final-adversarial-{name}.stderr").write_text(result.stderr)
    assert result.returncode == (1 if name == "script" else 2), (name, result.returncode, result.stderr)
    report = json.loads(result.stdout)
    assert report["phase_acceptance_pending"] == phases
    assert report["physical_device_verification"]["state"] == "planned"
    evidence = report["component_receipts"]
    observed = {row["component"]: row["reason"] for row in evidence["inconsistencies"]}
    assert observed == expected, observed
    assert evidence["matched"] == 0 and evidence["manual_review"] == 1
    assert evidence["manual_components"] == [{"package": "P10-01", "component": "historical-manual"}]
    print(json.dumps({"command": name, "exit": result.returncode, "immutable_files": len(original),
                      "rejected": len(observed), "legacy_manual": evidence["manual_components"]}))

receipt = fixture / "docs/status.json"
text = receipt.read_text().replace('{"phase_gates":', r'{"phase\u005fgates":[],"phase_gates":', 1)
receipt.write_text(text)
bad_ledger = snapshot()
ledger = subprocess.run(["/usr/bin/sandbox-exec", "-p", profile, *commands["script"]], cwd=fixture,
                        capture_output=True, text=True, check=False)
assert snapshot() == bad_ledger
assert ledger.returncode == 2 and ledger.stdout == ""
assert ledger.stderr.strip() == "Release evidence report could not read the project ledgers."
print(json.dumps({"duplicate_ledger": {"exit": ledger.returncode, "immutable_files": len(bad_ledger)}}))
