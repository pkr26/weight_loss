"""Independent admission process tests; all paths are task-owned synthetic fixtures."""
import pathlib
import sqlite3
import subprocess
import sys
import tempfile
import time
import uuid
from tree_snapshot import snapshot

# For simulator set worker commands to `xcrun simctl spawn DEVICE BINARY` and
# pass a synthetic parent under that simulator's actual NSTemporaryDirectory.
source_worker, admission_worker, parent_text, *prefix = sys.argv[1:]
parent = pathlib.Path(parent_text) / ('admission-independent-' + str(uuid.uuid4()))
parent.mkdir(mode=0o700)

def cmd(worker, *args): return prefix + [worker] + [str(a) for a in args]
def run(worker, *args):
    p = subprocess.run(cmd(worker, *args), capture_output=True, text=True, timeout=60)
    print('COMMAND', args[0], 'EXIT', p.returncode, 'OUT', p.stdout.strip(), 'ERR', p.stderr.strip(), flush=True)
    assert p.returncode == 0, (args, p.returncode, p.stdout, p.stderr)
    return p.stdout.strip()
def start(worker, *args):
    p = subprocess.Popen(cmd(worker, *args), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    first = p.stdout.readline().strip(); print('START', args[0], first, flush=True)
    return p, first
def finish(p):
    out, err = p.communicate(timeout=45)
    print('FINISH', p.returncode, out.strip(), err.strip(), flush=True)
    assert p.returncode == 0

def paths(label):
    case = parent / label; case.mkdir(mode=0o700)
    return case / 'stage-root', case / 'source'
def seed(source): assert 'SEED_PROCESS_COMPLETED' in run(source_worker, 'seed-and-exit', source)
def create(root, source, stages, size):
    assert 'ROOT_CREATED' in run(admission_worker, 'create-root', root, source, stages, size)
def admit(mode, root, source, stages, size): return run(admission_worker, mode, root, source, stages, size)
def total(source): return sum((source / ('GuestRepository.sqlite' + suffix)).stat().st_size for suffix in ('', '-wal', '-shm') if (source / ('GuestRepository.sqlite' + suffix)).exists())
def assert_refusal(text): assert text.startswith('REFUSED|'), text

# Worker create/holder process runs with complete SwiftData guest repository and
# retains its source lease until process exit. Compare only after write commits.
root, source = paths('live-source')
holder, line = start(source_worker, 'seed-live-hold', source)
assert line == 'LIVE_STORE_LOCK_HELD'
create(root, source, 2, 100_000_000)
source_before, root_before = snapshot(source), snapshot(root)
assert_refusal(admit('admit', root, source, 2, 100_000_000))
assert snapshot(source) == source_before and snapshot(root) == root_before
finish(holder)
source_before = snapshot(source)
result = admit('admit', root, source, 2, 100_000_000)
assert result.startswith('ADMITTED|') and snapshot(source) == source_before
print('LIVE_REPOSITORY_LEASE_AND_POST_EXIT_ADMISSION_PASSED', flush=True)

# A valid source must retain the paired WAL/SHM set, and no hard or symbolic
# link to an outside object may be treated as an owned repository member.
for tamper in ('unpaired-wal', 'hardlink-db', 'symlink-db', 'extra-file'):
    import os
    badroot, badsource = paths('bad-source-' + tamper); seed(badsource)
    outside = badsource.parent / 'outside'
    db = badsource / 'GuestRepository.sqlite'
    if tamper == 'unpaired-wal':
        wal, shm = badsource / 'GuestRepository.sqlite-wal', badsource / 'GuestRepository.sqlite-shm'
        assert wal.exists() and shm.exists()
        shm.unlink()
    elif tamper == 'hardlink-db':
        os.link(db, outside)
    elif tamper == 'symlink-db':
        db.rename(outside); db.symlink_to(outside)
    else:
        (badsource / 'unexpected').write_bytes(b'foreign')
    create(badroot, badsource, 2, 100_000_000)
    before, original = snapshot(badroot), snapshot(badsource)
    sentinel = outside.read_bytes() if outside.exists() else None
    assert_refusal(admit('admit', badroot, badsource, 2, 100_000_000))
    assert snapshot(badroot) == before and snapshot(badsource) == original
    if sentinel is not None: assert outside.read_bytes() == sentinel
    print('UNSAFE_SOURCE_REJECTED', tamper, flush=True)

# A completed stage owner has exited; injected complete-marker verification
# failure must reject without touching that stage or source.
before, original = snapshot(root), snapshot(source)
assert_refusal(admit('reject-completion', root, source, 2, 100_000_000))
assert snapshot(root) == before and snapshot(source) == original
print('EXISTING_COMPLETE_PROTECTION_REJECTION_PRESERVES_BYTES', flush=True)

# A root explicitly bound to a different device must reject the source marker.
root, source = paths('identity-mismatch'); seed(source)
assert 'ROOT_CREATED' in run(admission_worker, 'create-root-wrong-identity', root, source, 2, 100_000_000)
before, original = snapshot(root), snapshot(source)
result = admit('admit-wrong-identity', root, source, 2, 100_000_000)
assert 'identityMismatch' in result, result
assert snapshot(root) == before and snapshot(source) == original
print('SOURCE_IDENTITY_MISMATCH_PRESERVES_INPUTS', flush=True)

# Valid database from workspace B behind workspace A marker: schema and SQLite
# integrity still pass; admission must validate semantic workspace binding.
root, source = paths('forged-workspace-marker')
assert 'OTHER_WORKSPACE_SEED_COMPLETED' in run(source_worker, 'seed-other-workspace', source)
marker = source / 'repository.version'
contents = marker.read_bytes()
before_id = b'00000000-0000-4000-8000-000000000009'
after_id = b'00000000-0000-4000-8000-000000000001'
assert before_id in contents
marker.write_bytes(contents.replace(before_id, after_id))
run(source_worker, 'prepare-attributes', source)
create(root, source, 2, 100_000_000)
original = snapshot(source)
assert_refusal(admit('admit', root, source, 2, 100_000_000))
assert snapshot(source) == original
assert not list(root.glob('stage-*/complete.version'))
print('CROSS_WORKSPACE_DATABASE_BEHIND_VALID_MARKER_REFUSED', flush=True)

# Matching workspace with a forged device marker must not validate another
# device's command fingerprint as though it belonged to this identity.
root, source = paths('forged-device-marker')
assert 'OTHER_DEVICE_SEED_COMPLETED' in run(source_worker, 'seed-other-device', source)
marker = source / 'repository.version'
contents = marker.read_bytes()
assert b'00000000-0000-4000-8000-000000000009' in contents
marker.write_bytes(contents.replace(b'00000000-0000-4000-8000-000000000009', b'00000000-0000-4000-8000-000000000002'))
run(source_worker, 'prepare-attributes', source)
create(root, source, 2, 100_000_000)
original = snapshot(source)
assert_refusal(admit('admit', root, source, 2, 100_000_000))
assert snapshot(source) == original
assert not list(root.glob('stage-*/complete.version'))
print('FORGED_DEVICE_MARKER_REFUSED', flush=True)

# SQLite remains structurally valid while its semantic clock or latest record
# disagrees with durable command receipts.
for case in ('clock', 'latest-payload', 'receipt-fingerprint'):
    root, source = paths('semantic-' + case); seed(source)
    db = sqlite3.connect(str(source / 'GuestRepository.sqlite'))
    tables = [x[0] for x in db.execute("SELECT name FROM sqlite_master WHERE type='table'")]
    if case == 'clock':
        table = next(t for t in tables if t.upper().endswith('REVISIONCLOCK'))
        db.execute('UPDATE "' + table + '" SET ZVALUE=ZVALUE+7')
    elif case == 'latest-payload':
        table = next(t for t in tables if t.upper().endswith('RECORD'))
        db.execute('UPDATE "' + table + '" SET ZPAYLOAD=?', (sqlite3.Binary(b'forged current record'),))
    else:
        table = next(t for t in tables if t.upper().endswith('RECEIPT'))
        db.execute('UPDATE "' + table + '" SET ZFINGERPRINT=?', (sqlite3.Binary(bytes(32)),))
    assert db.execute('SELECT changes()').fetchone()[0] == 1
    db.commit(); db.close()
    run(source_worker, 'prepare-attributes', source)
    create(root, source, 2, 100_000_000)
    original = snapshot(source)
    assert_refusal(admit('admit', root, source, 2, 100_000_000))
    assert snapshot(source) == original
    assert not list(root.glob('stage-*/complete.version'))
    print('SEMANTIC_SOURCE_INCONSISTENCY_REFUSED', case, flush=True)

# Completion and count limit, both exact and one byte under the real source.
root, source = paths('byte-too-small'); seed(source); byte_count = total(source)
create(root, source, 2, byte_count - 1)
before, original = snapshot(root), snapshot(source)
assert_refusal(admit('admit', root, source, 2, byte_count - 1))
assert snapshot(root) == before and snapshot(source) == original
root, source = paths('byte-exact'); seed(source); byte_count = total(source)
create(root, source, 1, byte_count)
result = admit('admit', root, source, 1, byte_count)
assert result.startswith('ADMITTED|') and int(result.split('|')[2]) == byte_count
before, original = snapshot(root), snapshot(source)
assert_refusal(admit('admit', root, source, 1, byte_count))
assert snapshot(root) == before and snapshot(source) == original
print('EXACT_BYTE_AND_COUNT_LIMITS_PASSED', flush=True)

# Failure at each step leaves evidence; no subsequent admission adopts or
# deletes incomplete entries. Starting each from an independent fresh root.
for failure in ('inject-directory', 'inject-marker', 'inject-copy', 'inject-completion'):
    root, source = paths(failure); seed(source); create(root, source, 3, 100_000_000)
    assert 'INJECTED_REFUSAL|' in admit(failure, root, source, 3, 100_000_000)
    before, original = snapshot(root), snapshot(source)
    assert_refusal(admit('admit', root, source, 3, 100_000_000))
    assert snapshot(root) == before and snapshot(source) == original
    print('INCOMPLETE_STAGE_RETAINED', failure, flush=True)

# A paused writer holds both admission and source locks; another process cannot
# reserve or mutate its partial stage. A separate contender also sees a busy
# completed stage while its owner process is still alive.
root, source = paths('copy-contention'); seed(source); create(root, source, 2, 100_000_000)
writer, line = start(admission_worker, 'copy-held', root, source, 2, 100_000_000)
assert line == 'COPY_LOCKS_HELD_EMPTY_PROTECTED_DESTINATION', line
before, original = snapshot(root), snapshot(source)
assert_refusal(admit('admit', root, source, 2, 100_000_000))
assert snapshot(root) == before and snapshot(source) == original
finish(writer)
print('CONCURRENT_RESERVATION_BLOCKED_WHILE_COPY_HOLDS_LOCKS', flush=True)

root, source = paths('stage-contention'); seed(source); create(root, source, 2, 100_000_000)
holder, line = start(admission_worker, 'admit-hold', root, source, 2, 100_000_000)
assert line.startswith('ADMITTED|'), line
before, original = snapshot(root), snapshot(source)
assert_refusal(admit('admit', root, source, 2, 100_000_000))
assert snapshot(root) == before and snapshot(source) == original
finish(holder)
assert admit('admit', root, source, 2, 100_000_000).startswith('ADMITTED|')
print('LIVE_STAGE_LEASE_BLOCKED_UNTIL_OWNER_EXIT', flush=True)

# SIGKILL at the empty-destination barrier leaves the partial stage in place;
# after process death a new admission must not adopt it or erase it.
root, source = paths('copy-crash'); seed(source); create(root, source, 2, 100_000_000)
crash = subprocess.run(cmd(admission_worker, 'copy-crash', root, source, 2, 100_000_000), capture_output=True, text=True, timeout=30)
print('COPY_PROCESS_SIGKILLED', crash.returncode, crash.stdout.strip(), crash.stderr.strip(), flush=True)
assert crash.returncode != 0 and 'COPY_LOCKS_HELD_EMPTY_PROTECTED_DESTINATION' in crash.stdout
before, original = snapshot(root), snapshot(source)
assert_refusal(admit('admit', root, source, 2, 100_000_000))
assert snapshot(root) == before and snapshot(source) == original
print('CRASH_PARTIAL_PRESERVED', flush=True)

# The verifier can refuse an empty destination, with no content copied.
root, source = paths('destination-protection'); seed(source); create(root, source, 3, 100_000_000)
assert_refusal(admit('reject-destination', root, source, 3, 100_000_000))
files = list(root.glob('stage-*/snapshot/snapshot.sqlite'))
assert len(files) == 1 and files[0].stat().st_size == 0
before, original = snapshot(root), snapshot(source)
assert_refusal(admit('admit', root, source, 3, 100_000_000))
assert snapshot(root) == before and snapshot(source) == original
print('PROTECTION_FAILURE_PRECEDES_FIRST_DESTINATION_BYTE', flush=True)

# An unknown symlink, hardlink, or other unrelated entry must never be
# followed, adopted, or erased. Outside sentinels are also fingerprinted.
for kind in ('file', 'symlink', 'hardlink'):
    root, source = paths('unknown-' + kind); seed(source); create(root, source, 3, 100_000_000)
    outside = root.parent / 'outside'; outside.write_bytes(b'independent synthetic sentinel')
    unknown = root / 'foreign-entry'
    if kind == 'file': unknown.write_bytes(b'unknown synthetic')
    elif kind == 'symlink': unknown.symlink_to(outside)
    else: import os; os.link(outside, unknown)
    before, original, sentinel = snapshot(root), snapshot(source), outside.read_bytes()
    assert_refusal(admit('admit', root, source, 3, 100_000_000))
    assert snapshot(root) == before and snapshot(source) == original and outside.read_bytes() == sentinel
    print('UNKNOWN_ENTRY_PRESERVED', kind, flush=True)

for mode in ('grow-source', 'replace-source'):
    root, source = paths(mode); seed(source); create(root, source, 3, 100_000_000)
    assert_refusal(admit(mode, root, source, 3, 100_000_000))
    before, original = snapshot(root), snapshot(source)
    assert_refusal(admit('admit', root, source, 3, 100_000_000))
    assert snapshot(root) == before and snapshot(source) == original
    print('CHANGED_SOURCE_FAILED_CLOSED_AND_PARTIAL_PRESERVED', mode, flush=True)

# Growth after the initial size check must remain under the streamed-byte cap.
root, source = paths('growth-stream-cap'); seed(source); byte_count = total(source)
create(root, source, 2, byte_count + 1)
outcome = admit('grow-source', root, source, 2, byte_count + 1)
assert 'capacityExceeded' in outcome, outcome
copied = sum(p.stat().st_size for p in root.glob('stage-*/snapshot/*') if p.is_file())
assert copied <= byte_count + 1, (copied, byte_count)
print('STREAM_GROWTH_STAYED_UNDER_BYTE_CAP', copied, byte_count + 1, flush=True)
print('TASK_ROOT', parent, flush=True)
