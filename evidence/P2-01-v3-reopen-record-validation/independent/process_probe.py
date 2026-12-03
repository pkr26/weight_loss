import hashlib
import json
from pathlib import Path
import sqlite3
import stat
import subprocess
import sys
import tempfile

worker = Path(sys.argv[1]).resolve()
base = Path(sys.argv[2]).absolute()
owner_sample = Path(subprocess.check_output(["/usr/bin/getconf", "DARWIN_USER_TEMP_DIR"]).decode().strip()).resolve()
assert base.resolve() != owner_sample and owner_sample in base.resolve(strict=True).parents
expected_mode = sys.argv[3]
assert expected_mode in ("require", "fault-bypass")


def run(mode, locator, workspace):
    process = subprocess.run([str(worker), mode, str(locator), str(workspace)], capture_output=True,
                             text=True, check=False, timeout=45)
    assert process.returncode == 0, (mode, process.returncode, process.stderr)
    return process.stdout.splitlines(), process.stderr.splitlines()


def inspect_live(workspace, locator, unrelated):
    entries = {}
    for base in (workspace, locator, unrelated):
        items = [base]
        if base.is_dir():
            items.extend(sorted(base.rglob("*")))
        for entry in items:
            components = entry.relative_to(base).parts
            if "GuestRepositoryPreflightV2" in components:
                continue
            info = entry.lstat()
            kind = stat.S_IFMT(info.st_mode)
            assert kind in (stat.S_IFDIR, stat.S_IFREG), entry
            relative = str(Path(base.name) / entry.relative_to(base))
            result = {"kind": kind, "mode": stat.S_IMODE(info.st_mode)}
            if kind == stat.S_IFREG:
                result["content"] = hashlib.sha256(entry.read_bytes()).hexdigest()
                result["size"] = info.st_size
                result["links"] = info.st_nlink
            entries[relative] = result
    return entries


def seed(case):
    test_dir = base / case
    test_dir.mkdir(mode=0o700)
    locator = test_dir / "locator"
    workspace = test_dir / "workspace"
    unrelated = test_dir / "unrelated-synthetic.txt"
    unrelated.write_bytes(b"preserve synthetic file")
    events, _ = run("create", locator, workspace)
    identity, = [row.split("|", 1)[1] for row in events if row.startswith("IDENTITY|")]
    assert "SEEDED" in events
    database, = workspace.rglob("GuestRepository.sqlite")
    return locator, workspace, unrelated, identity, database


def alter(db, owner, kind):
    with sqlite3.connect(db) as connection:
        assert connection.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
        row, = connection.execute("SELECT ZWORKSPACEID, ZPAYLOAD FROM ZRECORD").fetchall()
        assert row == (owner, b"synthetic-lifecycle"), row
        if kind == "foreign-workspace":
            value = "00000000-0000-4000-8000-000000000099"
            assert value != owner
            assert connection.execute("UPDATE ZRECORD SET ZWORKSPACEID = ?", (value,)).rowcount == 1
            assert connection.execute("SELECT ZWORKSPACEID FROM ZRECORD").fetchone() == (value,)
        elif kind == "mismatched-payload":
            value = b"semantic mismatch fixture"
            assert connection.execute("UPDATE ZRECORD SET ZPAYLOAD = ?", (value,)).rowcount == 1
            assert connection.execute("SELECT ZPAYLOAD FROM ZRECORD").fetchone() == (value,)
        else:
            raise AssertionError(kind)
        connection.commit()
        count, = connection.execute("SELECT COUNT(*) FROM ZRECEIPT").fetchone()
        assert count == 1
        assert connection.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
    connection.close()


locator, workspace, unrelated, owner, _ = seed("healthy")
before = inspect_live(workspace, locator, unrelated)
events, errors = run("open", locator, workspace)
assert events == [f"IDENTITY|{owner}", "READ|synthetic-lifecycle"]
assert not any("ERROR|" in row for row in errors)
report = {"mode": expected_mode, "healthy": {"same_identity": True, "seeded_payload_returned": True},
          "cases": {}}

for case in ("foreign-workspace", "mismatched-payload"):
    locator, workspace, unrelated, owner, db = seed(case)
    alter(db, owner, case)
    before = inspect_live(workspace, locator, unrelated)
    events, errors = run("open", locator, workspace)
    after = inspect_live(workspace, locator, unrelated)
    if expected_mode == "require":
        assert events == ["ERROR|unavailable"], events
        assert not any(owner in line for line in events + errors)
        assert before == after, [key for key in before.keys() | after.keys() if before.get(key) != after.get(key)]
        repeat, repeat_errors = run("open", locator, workspace)
        assert repeat == events and not any(owner in line for line in repeat_errors)
        assert inspect_live(workspace, locator, unrelated) == before
        report["cases"][case] = {
            "sqlite_integrity": "ok", "both_attempts_denied": True,
            "owner_identity_emitted": False, "unchanged_live_entries": len(before),
            "unchanged_live_files": sum("content" in entry for entry in before.values()),
            "errors": events,
        }
    else:
        assert f"IDENTITY|{owner}" in events, events
        assert events[-1] in ("ERROR|unavailable", "ERROR|invalidState"), events
        assert not any(line.startswith("READ|") for line in events)
        report["cases"][case] = {
            "sqlite_integrity": "ok", "owner_identity_emitted": True,
            "rejected_only_on_read": True,
            "live_entries_changed": before != after,
        }

print(json.dumps(report, indent=2))
