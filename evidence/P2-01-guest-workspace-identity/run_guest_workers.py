import hashlib
import pathlib
import subprocess
import sys
import time
import uuid

device = 'BE6EFAC6-1648-4781-A7FA-F00AD4DACC93'
worker = '/tmp/wl-guest-independent.GjGcUc/guest-worker'
root = pathlib.Path('/Users/tim/Library/Developer/CoreSimulator/Devices') / device / 'data/tmp' / ('guest-process-' + str(uuid.uuid4()))
root.mkdir()

def command(mode, directory):
    return ['xcrun', 'simctl', 'spawn', device, worker, mode, str(directory)]

def run(mode, directory, expected):
    p = subprocess.run(command(mode, directory), capture_output=True, text=True, timeout=30)
    print(mode, 'exit', p.returncode, 'output', p.stdout.strip(), 'stderr', p.stderr.strip(), flush=True)
    assert p.returncode == 0 and p.stdout.strip().startswith(expected)
    return p.stdout.strip()

def fingerprint(directory):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in directory.iterdir()}

normal = root / 'normal'
holder = subprocess.Popen(command('hold-create', normal), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
first = holder.stdout.readline().strip()
print('holder first output', first, flush=True)
assert first == 'PENDING_LOCK_HELD'
run('expect-busy', normal, 'EXPECTED_BUSY')
run('expect-invalid-create', normal, 'EXPECTED_INVALID_CREATE')
out, err = holder.communicate(timeout=30)
print('holder final exit', holder.returncode, 'output', out.strip(), 'stderr', err.strip(), flush=True)
assert holder.returncode == 0 and out.strip().startswith('CREATED|')
identifiers = out.strip().split('|', 1)[1]
assert run('load', normal, 'LOADED|') == 'LOADED|' + identifiers
assert run('load', normal, 'LOADED|') == 'LOADED|' + identifiers
print('SEPARATE_PROCESS_CREATE_CONTENTION_RELAUNCH_PASSED', flush=True)

crashed = root / 'crashed'
p = subprocess.run(command('crash-create', crashed), capture_output=True, text=True, timeout=15)
print('crash-create exit', p.returncode, 'stdout', p.stdout.strip(), 'stderr', p.stderr.strip(), flush=True)
assert p.returncode != 0 and 'PENDING_LOCK_HELD' in p.stdout
before = fingerprint(crashed)
assert set(before) == {'.identity.lock', '.identity.pending'}
run('expect-invalid-load', crashed, 'EXPECTED_INVALID_LOAD')
run('expect-invalid-create', crashed, 'EXPECTED_INVALID_CREATE')
assert fingerprint(crashed) == before
print('CRASH_PARTIAL_STATE_PRESERVED', flush=True)

uncertain = root / 'uncertain'
run('indeterminate', uncertain, 'EXPECTED_INDETERMINATE')
before = fingerprint(uncertain)
first = run('load', uncertain, 'LOADED|')
assert run('load', uncertain, 'LOADED|') == first
assert fingerprint(uncertain) == before
print('POST_COMMIT_INDETERMINATE_RECOVERED_WITHOUT_REGENERATION', flush=True)
print('ROOT', root, flush=True)
