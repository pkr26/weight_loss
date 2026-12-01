"""Separate simulator process checks against isolated synthetic records."""
import hashlib
import pathlib
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import uuid

device, worker = sys.argv[1:3]
parent = pathlib.Path('/Users/tim/Library/Developer/CoreSimulator/Devices') / device / 'data/tmp' / ('independent-local-repo-' + str(uuid.uuid4()))
parent.mkdir()
root = parent / 'store'

def command(mode, target=root):
    return ['xcrun', 'simctl', 'spawn', device, worker, mode, str(target)]
def run(mode, expected, target=root):
    p = subprocess.run(command(mode, target), capture_output=True, text=True, timeout=40)
    print(mode, 'exit', p.returncode, 'stdout', p.stdout.strip(), 'stderr', p.stderr.strip(), flush=True)
    assert p.returncode == 0 and expected in p.stdout, (mode, p.returncode, p.stdout, p.stderr)
    return p
def originals():
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in root.iterdir() if p.is_file()}

holder = subprocess.Popen(command('create-hold-crash'), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
first = holder.stdout.readline().strip()
print('holder', first, flush=True)
assert first == 'POST_SAVE_INDETERMINATE_LOCK_HELD'
run('expect-busy', 'EXPECTED_BUSY')
out, err = holder.communicate(timeout=25)
print('holder exit', holder.returncode, 'stdout', out.strip(), 'stderr', err.strip(), flush=True)
assert holder.returncode != 0
run('recover-and-apply', 'CRASH_REPLAY_AND_GLOBAL_REVISION_PASSED')

before = originals()
run('expect-workspace-mismatch', 'EXPECTED_IDENTITY_MISMATCH')
assert originals() == before
run('expect-device-mismatch', 'EXPECTED_IDENTITY_MISMATCH')
assert originals() == before
print('MISMATCH_IDENTITIES_ORIGINAL_BYTES_UNCHANGED', flush=True)

run('actual-save-failure', 'ACTUAL_SAVE_FAILURE_INDETERMINATE')
run('verify-after-save-failure', 'FAILED_SAVE_ROLLBACK_AND_RECONCILIATION_PASSED')
run('audit-preflight', 'PREFLIGHT_OWNER_AND_EXCLUSION_CHECKED')

# Mutate only a detached, task-owned synthetic store after all writers exit.
# Seed a huge clock/latest revision without the impossible number of receipts.
# This must fail semantic validation; it does not exercise the overflow branch.
overflow = parent / 'overflow-store'
shutil.copytree(root, overflow, copy_function=shutil.copy2)
def sql_state(database):
    tables = [row[0] for row in database.execute("SELECT name FROM sqlite_master WHERE type='table'")]
    target = lambda suffix: next(t for t in tables if t.upper().endswith(suffix))
    record, receipt, clock = target('RECORD'), target('RECEIPT'), target('REVISIONCLOCK')
    def rows(table): return database.execute('SELECT * FROM "' + table.replace('"', '""') + '" ORDER BY Z_PK').fetchall()
    return (record, receipt, clock, rows(record), rows(receipt), rows(clock))
db = sqlite3.connect(str(overflow / 'GuestRepository.sqlite'))
try:
    record, receipt, clock, _, _, _ = sql_state(db)
    record_five = '00000000-0000-4000-8000-000000000005'
    command_105 = '00000000-0000-4000-8000-000000000069'
    assert db.execute('UPDATE "' + record + '" SET ZREVISION = ? WHERE ZRECORDID = ?', (2**63 - 1, record_five)).rowcount == 1
    assert db.execute('UPDATE "' + receipt + '" SET ZRESULTREVISION = ? WHERE ZCOMMANDID = ?', (2**63 - 1, command_105)).rowcount == 1
    db.execute('UPDATE "' + clock.replace('"', '""') + '" SET ZVALUE = ?', (2**63 - 1,))
    db.commit()
    expected_state = sql_state(db)
    assert len(expected_state[-1]) == 1
finally:
    db.close()
run('prepare-synthetic-attributes', 'SYNTHETIC_ATTRIBUTES_PREPARED', overflow)
run('expect-corrupt-read', 'INCONSISTENT_READ_REJECTED', overflow)
run('expect-corrupt-replay', 'INCONSISTENT_REPLAY_REJECTED', overflow)
db = sqlite3.connect(str(overflow / 'GuestRepository.sqlite'))
try: assert sql_state(db) == expected_state
finally: db.close()
print('INCONSISTENT_MAX_CLOCK_RECORD_RECEIPT_UNCHANGED', flush=True)

# Mutate only detached synthetic clones, keeping SQLite structurally valid while
# breaking domain invariants. Each read/replay runs in a new process.
tamper_modes = ['missing-clock', 'clock-too-low', 'receipt-above-clock',
                'malformed-command-id', 'malformed-fingerprint', 'unknown-record-version',
                'foreign-record-workspace', 'record-receipt-disagree', 'duplicate-receipt-revision', 'deleted-superseded-receipt']
for index, tamper in enumerate(tamper_modes):
    target = parent / ('tampered-' + str(index))
    shutil.copytree(root, target, copy_function=shutil.copy2)
    db = sqlite3.connect(str(target / 'GuestRepository.sqlite'))
    try:
        record, receipt, clock, _, _, _ = sql_state(db)
        if tamper == 'missing-clock': db.execute('DELETE FROM "' + clock + '"')
        elif tamper == 'clock-too-low': db.execute('UPDATE "' + clock + '" SET ZVALUE=1')
        elif tamper == 'receipt-above-clock': db.execute('UPDATE "' + receipt + '" SET ZRESULTREVISION=99 WHERE ZCOMMANDID=?', ('00000000-0000-4000-8000-000000000065',))
        elif tamper == 'malformed-command-id': db.execute('UPDATE "' + receipt + '" SET ZCOMMANDID=? WHERE ZCOMMANDID=?', ('synthetic-invalid', '00000000-0000-4000-8000-000000000065'))
        elif tamper == 'malformed-fingerprint': db.execute('UPDATE "' + receipt + '" SET ZFINGERPRINT=? WHERE ZCOMMANDID=?', (sqlite3.Binary(b'x'), '00000000-0000-4000-8000-000000000065'))
        elif tamper == 'unknown-record-version': db.execute('UPDATE "' + record + '" SET ZSCHEMAVERSION=987 WHERE ZRECORDID=?', ('00000000-0000-4000-8000-000000000003',))
        elif tamper == 'foreign-record-workspace': db.execute('UPDATE "' + record + '" SET ZWORKSPACEID=? WHERE ZRECORDID=?', ('00000000-0000-4000-8000-000000000009', '00000000-0000-4000-8000-000000000003'))
        elif tamper == 'record-receipt-disagree': db.execute('UPDATE "' + record + '" SET ZPAYLOAD=? WHERE ZRECORDID=?', (sqlite3.Binary(b'tampered synthetic'), '00000000-0000-4000-8000-000000000005'))
        elif tamper == 'duplicate-receipt-revision': db.execute('UPDATE "' + receipt + '" SET ZRESULTREVISION=1 WHERE ZCOMMANDID=?', ('00000000-0000-4000-8000-000000000066',))
        elif tamper == 'deleted-superseded-receipt': db.execute('DELETE FROM "' + receipt + '" WHERE ZCOMMANDID=?', ('00000000-0000-4000-8000-000000000068',))
        else: raise AssertionError(tamper)
        assert db.execute('SELECT changes()').fetchone()[0] == 1, tamper
        db.commit()
        before = sql_state(db)
    finally:
        db.close()
    run('prepare-synthetic-attributes', 'SYNTHETIC_ATTRIBUTES_PREPARED', target)
    run('expect-corrupt-read', 'INCONSISTENT_READ_REJECTED', target)
    run('expect-corrupt-replay', 'INCONSISTENT_REPLAY_REJECTED', target)
    db = sqlite3.connect(str(target / 'GuestRepository.sqlite'))
    try: assert sql_state(db) == before, tamper
    finally: db.close()
    print('INCONSISTENT_SEMANTICS_REJECTED_WITH_ROWS_PRESERVED', tamper, flush=True)

# Inspect only a detached copy after all writer processes have exited.
with tempfile.TemporaryDirectory(prefix='detached-inspection-', dir=parent) as inspection:
    copy = pathlib.Path(inspection)
    for suffix in ('', '-wal', '-shm'):
        source = root / ('GuestRepository.sqlite' + suffix)
        if source.exists(): shutil.copy2(source, copy / source.name)
    db = sqlite3.connect('file:' + str(copy / 'GuestRepository.sqlite') + '?mode=ro', uri=True)
    try:
        tables = [row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        columns = [column[1] for table in tables for column in db.execute('PRAGMA table_info("' + table.replace('"', '""') + '")')]
        names = [''.join(c for c in name.lower() if c.isalnum()) for name in tables + columns]
        assert not any('outbox' in name or 'accountgeneration' in name for name in names), names
        assert any('record' in name for name in names) and any('receipt' in name for name in names), names
        print('DETACHED_SCHEMA_NO_OUTBOX_OR_ACCOUNT_GENERATION', sorted(tables), flush=True)
    finally:
        db.close()
print('TASK_ROOT', parent, flush=True)
