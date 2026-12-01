"""V1 preservation, V2 replay and receipt-schema audit on synthetic stores."""
import base64
import hashlib
import json
import pathlib
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import uuid

device, old_worker, new_worker = sys.argv[1:4]
parent = pathlib.Path('/Users/tim/Library/Developer/CoreSimulator/Devices') / device / 'data/tmp' / ('independent-private-receipts-' + str(uuid.uuid4()))
parent.mkdir()
v1_parent = parent / 'v1-fixture'; v1_parent.mkdir()
v1 = v1_parent / 'GuestLocalRepositoryV1'
v2_sibling = v1_parent / 'GuestLocalRepositoryV2'
normal_parent = parent / 'normal-v2'; normal_parent.mkdir()
v2 = normal_parent / 'GuestLocalRepositoryV2'

def command(binary, mode, root): return ['xcrun', 'simctl', 'spawn', device, binary, mode, str(root)]
def run(binary, mode, root, expected):
    p = subprocess.run(command(binary, mode, root), capture_output=True, text=True, timeout=45)
    print(mode, 'exit', p.returncode, 'stdout', p.stdout.strip(), 'stderr', p.stderr.strip(), flush=True)
    assert p.returncode == 0 and expected in p.stdout, (mode, p.returncode, p.stdout, p.stderr)
    return p
def fingerprints(root): return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in root.iterdir() if p.is_file()}
def holder(binary, root):
    p = subprocess.Popen(command(binary, 'create-hold-crash', root), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    first = p.stdout.readline().strip()
    print('holder', first, flush=True)
    assert first == 'POST_SAVE_INDETERMINATE_LOCK_HELD'
    return p
def end_holder(p):
    out, err = p.communicate(timeout=25)
    print('holder exit', p.returncode, 'stdout', out.strip(), 'stderr', err.strip(), flush=True)
    assert p.returncode != 0

old = holder(old_worker, v1)
end_holder(old)
before = fingerprints(v1)
assert 'GuestRepository.sqlite' in before and 'repository.version' in before
run(new_worker, 'expect-v1-open-refused', v1, 'V1_OPEN_REJECTED')
assert fingerprints(v1) == before
run(new_worker, 'expect-v1-sibling-refused', v2_sibling, 'V1_SIBLING_CREATION_REJECTED')
assert not v2_sibling.exists() and fingerprints(v1) == before
print('ACTUAL_V1_STORE_AND_SIDECARS_UNCHANGED', sorted(before), flush=True)

active = holder(new_worker, v2)
run(new_worker, 'expect-busy', v2, 'EXPECTED_BUSY')
end_holder(active)
run(new_worker, 'recover-and-apply', v2, 'CRASH_REPLAY_AND_CURRENT_RECORD_PASSED')
before = fingerprints(v2)
run(new_worker, 'expect-identity-mismatch', v2, 'EXPECTED_IDENTITY_MISMATCH')
assert fingerprints(v2) == before
run(new_worker, 'actual-save-failure', v2, 'ACTUAL_SAVE_FAILURE_INDETERMINATE_SIDECARS_RECHECKED')
run(new_worker, 'verify-after-save-failure', v2, 'FAILED_SAVE_ROLLBACK_AND_RECONCILIATION_PASSED')

def sql_state(db):
    tables = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")]
    match = lambda suffix: next(t for t in tables if t.upper().endswith(suffix))
    record, receipt, clock = match('RECORD'), match('RECEIPT'), match('REVISIONCLOCK')
    def rows(table): return db.execute('SELECT * FROM "' + table + '" ORDER BY Z_PK').fetchall()
    return (record, receipt, clock, rows(record), rows(receipt), rows(clock))

# Examine only a detached copy after writers exited; no raw free-page scanning.
with tempfile.TemporaryDirectory(prefix='detached-schema-', dir=parent) as directory:
    snapshot = pathlib.Path(directory)
    for suffix in ('', '-wal', '-shm'):
        source = v2 / ('GuestRepository.sqlite' + suffix)
        if source.exists(): shutil.copy2(source, snapshot / source.name)
    db = sqlite3.connect('file:' + str(snapshot / 'GuestRepository.sqlite') + '?mode=ro', uri=True)
    try:
        record, receipt, clock, record_rows, receipt_rows, clock_rows = sql_state(db)
        tables = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        columns = [r[1] for r in db.execute('PRAGMA table_info("' + receipt + '")')]
        normalize = lambda x: ''.join(c for c in x.lower() if c.isalnum())
        assert not any(any(bad in normalize(name) for bad in ('payload', 'occurred', 'timestamp', 'updatedat', 'content')) for name in columns), columns
        allcolumns = [r[1] for table in tables for r in db.execute('PRAGMA table_info("' + table + '")')]
        assert not any('outbox' in normalize(n) or 'accountgeneration' in normalize(n) for n in tables + allcolumns)
        assert len(receipt_rows) == 5 and len(clock_rows) == 1
        historical = b'historical-private-payload-never-in-v2-receipt-A-7251'
        times = {1_723_456_789_000 + n for n in range(101, 106)}
        for row in record_rows:
            for value in row:
                if isinstance(value, bytes): assert historical not in value
                if isinstance(value, str): assert historical.decode() not in value
                if isinstance(value, int): assert value != 1_723_456_789_101
        for row in receipt_rows:
            for value in row:
                if isinstance(value, bytes): assert historical not in value
                if isinstance(value, str): assert historical.decode() not in value
                if isinstance(value, int): assert value not in times
        cmd = '00000000-0000-4000-8000-000000000065'
        digest = db.execute('SELECT ZFINGERPRINT FROM "' + receipt + '" WHERE ZCOMMANDID=?', (cmd,)).fetchone()[0]
        candidate = {'format': 'guest-local-mutation:2', 'workspace': '00000000-0000-4000-8000-000000000001',
                     'command': cmd, 'device': '00000000-0000-4000-8000-000000000002',
                     'occurredAt': 1_723_456_789_101, 'scope': 'localOnly',
                     'record': '00000000-0000-4000-8000-000000000003',
                     'payload': base64.b64encode(historical).decode('ascii')}
        guessed = hashlib.sha256(json.dumps(candidate, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).digest()
        assert digest == guessed
        print('V2_RECEIPT_COLUMNS_WITHOUT_PAYLOAD_OR_TIME', columns, flush=True)
        print('NO_OUTBOX_OR_ACCOUNT_GENERATION_TABLE_OR_COLUMN', sorted(tables), flush=True)
        print('KNOWN_METADATA_AND_GUESSED_SYNTHETIC_PAYLOAD_REPRODUCE_UNKEYED_DIGEST', flush=True)
    finally: db.close()

tamper_modes = ['latest-payload', 'latest-updated-at', 'latest-fingerprint', 'missing-clock', 'deleted-superseded-receipt', 'unknown-record-version']
for index, tamper in enumerate(tamper_modes):
    target = normal_parent / ('tampered-' + str(index))
    shutil.copytree(v2, target, copy_function=shutil.copy2)
    db = sqlite3.connect(str(target / 'GuestRepository.sqlite'))
    try:
        record, receipt, clock, _, _, _ = sql_state(db)
        if tamper == 'latest-payload': db.execute('UPDATE "' + record + '" SET ZPAYLOAD=? WHERE ZRECORDID=?', (sqlite3.Binary(b'tampered synthetic'), '00000000-0000-4000-8000-000000000003'))
        elif tamper == 'latest-updated-at': db.execute('UPDATE "' + record + '" SET ZUPDATEDAT=ZUPDATEDAT+1 WHERE ZRECORDID=?', ('00000000-0000-4000-8000-000000000003',))
        elif tamper == 'latest-fingerprint': db.execute('UPDATE "' + receipt + '" SET ZFINGERPRINT=? WHERE ZCOMMANDID=?', (sqlite3.Binary(bytes(32)), '00000000-0000-4000-8000-000000000067'))
        elif tamper == 'missing-clock': db.execute('DELETE FROM "' + clock + '"')
        elif tamper == 'deleted-superseded-receipt': db.execute('DELETE FROM "' + receipt + '" WHERE ZCOMMANDID=?', ('00000000-0000-4000-8000-000000000068',))
        elif tamper == 'unknown-record-version': db.execute('UPDATE "' + record + '" SET ZSCHEMAVERSION=987 WHERE ZRECORDID=?', ('00000000-0000-4000-8000-000000000003',))
        assert db.execute('SELECT changes()').fetchone()[0] == 1
        db.commit(); before = sql_state(db)
    finally: db.close()
    run(new_worker, 'prepare-attributes', target, 'SYNTHETIC_ATTRIBUTES_PREPARED')
    run(new_worker, 'expect-corrupt-read', target, 'INCONSISTENT_READ_REJECTED')
    run(new_worker, 'expect-corrupt-replay', target, 'INCONSISTENT_REPLAY_REJECTED')
    db = sqlite3.connect(str(target / 'GuestRepository.sqlite'))
    try: assert sql_state(db) == before, tamper
    finally: db.close()
    print('INCONSISTENCY_REJECTED_ROWS_PRESERVED', tamper, flush=True)
print('TASK_ROOT', parent, flush=True)
