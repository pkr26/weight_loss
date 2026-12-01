"""Independent simulator processes against task-owned synthetic staging only."""
import hashlib
import pathlib
import subprocess
import sys
import uuid

device, worker = sys.argv[1:3]
parent = pathlib.Path('/Users/tim/Library/Developer/CoreSimulator/Devices') / device / 'data/tmp' / ('independent-recovery-' + str(uuid.uuid4()))
parent.mkdir()
root = parent / 'root'
outside = parent / 'outside-synthetic-sentinel'
outside.write_bytes(b'outside synthetic sentinel')

def command(mode, *args):
    return ['xcrun', 'simctl', 'spawn', device, worker, mode, str(root), *args]

def run(mode, expected, *args):
    p = subprocess.run(command(mode, *args), capture_output=True, text=True, timeout=30)
    print(mode, 'exit', p.returncode, 'stdout', p.stdout.strip(), 'stderr', p.stderr.strip(), flush=True)
    assert p.returncode == 0 and p.stdout.strip().startswith(expected)
    return p.stdout.strip()

def stage(id): return root / ('stage-' + id)
def fingerprint(directory):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in directory.iterdir()}
def ids(): return {p.name[6:] for p in root.iterdir() if p.name.startswith('stage-')}

run('create-root', 'ROOT_CREATED')
holder = subprocess.Popen(command('hold-and-crash'), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
line = holder.stdout.readline().strip()
print('holder', line, flush=True)
assert line.startswith('STAGE_HELD|')
first = line.split('|', 1)[1]
first_before = fingerprint(stage(first))
run('expect-busy', 'EXPECTED_BUSY', first)
assert fingerprint(stage(first)) == first_before
second = run('create-stage', 'STAGE_CREATED|').split('|', 1)[1]
assert second != first and stage(first).exists() and stage(second).exists()
run('cleanup', 'CLEANED', second)
assert not stage(second).exists() and fingerprint(stage(first)) == first_before
out, err = holder.communicate(timeout=25)
print('holder terminated', holder.returncode, 'stdout', out.strip(), 'stderr', err.strip(), flush=True)
assert holder.returncode != 0
assert fingerprint(stage(first)) == first_before
run('cleanup', 'CLEANED', first)
assert not stage(first).exists()
print('LIVE_LOCK_CRASH_AND_SEPARATE_STAGE_CLEANUP_PASSED', flush=True)

before = ids()
run('create-partial', 'PARTIAL_CREATED')
new = ids() - before
assert len(new) == 1
partial = new.pop()
partial_before = fingerprint(stage(partial))
run('expect-invalid', 'EXPECTED_', partial)
assert fingerprint(stage(partial)) == partial_before
print('CRASH_EQUIVALENT_PARTIAL_CREATE_PRESERVED', flush=True)

for mode in ['cleanup-partial-first', 'cleanup-partial-payload']:
    id = run('create-stage', 'STAGE_CREATED|').split('|', 1)[1]
    run(mode, 'PARTIAL_CLEANUP', id)
    residue = fingerprint(stage(id))
    assert residue
    run('expect-invalid', 'EXPECTED_', id)
    assert fingerprint(stage(id)) == residue
    print('PARTIAL_CLEANUP_PRESERVED', mode, flush=True)

assert outside.read_bytes() == b'outside synthetic sentinel'
print('OUTSIDE_SENTINEL_UNCHANGED', flush=True)
print('TASK_ROOT', parent, flush=True)
