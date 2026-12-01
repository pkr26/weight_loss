"""Independent failure-injection and dependency probes on a disposable copy."""
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

SOURCE = Path('/Users/tim/Desktop/zero/weight_loss')
OUT = Path('/tmp/foundation-independent-evidence')
OUT.mkdir(exist_ok=True)
WORK = Path(tempfile.mkdtemp(prefix='foundation-independent-copy-'))
COPY = WORK / 'repo'
shutil.copytree(SOURCE, COPY, symlinks=True, ignore=shutil.ignore_patterns('.git', '.build', '.DS_Store'))
print('COPY', COPY, flush=True)

def check(name):
    result = subprocess.run(['/usr/bin/python3', '-I', '-B', 'scripts/check_foundation.py'],
                            cwd=COPY, capture_output=True, text=True, timeout=300)
    log = result.stdout + result.stderr
    (OUT / (name + '.log')).write_text(log)
    print(name, 'exit', result.returncode, flush=True)
    return result.returncode, log

data_manifest = COPY / 'frontend/Packages/ProductData/Package.swift'
core_manifest = COPY / 'frontend/Packages/ProductCore/Package.swift'
data_original = data_manifest.read_text()
core_original = core_manifest.read_text()
dep = '.package(path: "../ProductCore")'
assert data_original.count(dep) == 1
changes = {
    'changed-local': data_original.replace(dep, '.package(path: "../ProductDesign")'),
    'extra-local': data_original.replace(dep, dep + ', .package(path: "../ProductDesign")'),
    'outside-local': data_original.replace(dep, '.package(path: "/private/tmp/outside-productcore")'),
    'remote': data_original.replace(dep, '.package(url: "https://example.invalid/productcore.git", from: "1.0.0")'),
}
try:
    for name, changed in changes.items():
        data_manifest.write_text(changed)
        rc, log = check(name)
        assert rc == 2 and 'FAIL:' in log and '== Plan structure ==' not in log, (name, rc, log[-1200:])
    data_manifest.write_text(data_original)
    assert '    targets: [' in core_original
    core_manifest.write_text(core_original.replace('    targets: [', '    dependencies: [.package(path: "../ProductDesign")],\n    targets: [', 1))
    rc, log = check('transitive-local')
    assert rc == 2 and 'FAIL:' in log and '== Plan structure ==' not in log, (rc, log[-1200:])
    core_manifest.write_text(core_original)

    injected = COPY / 'frontend/Packages/ProductData/Tests/ProtectedLocalStoreTests/IndependentInjectedFoundationFailure.swift'
    shutil.copyfile('/tmp/p2-independent-prep/foundation_injected_failure.swift', injected)
    rc, log = check('injected-failure')
    assert rc == 1 and 'INDEPENDENT_PRODUCTDATA_FAILURE_CANARY' in log, (rc, log[-3000:])
    assert 'FAIL: ProductData' in log and '== Deno backend unit tests ==' not in log
    match = re.search(r'INDEPENDENT_FOUNDATION_SCRATCH=([^\s]+)', log)
    assert match, 'No scratch marker found'
    scratch = Path(match.group(1))
    assert str(scratch).startswith('/private/tmp/weight-loss-foundation-')
    assert not scratch.exists(), f'scratch not cleaned: {scratch}'
    match = re.search(r'INDEPENDENT_FOUNDATION_FIXTURES=([^\s]+)', log)
    assert match, 'No fixture root marker found'
    fixtures = Path(match.group(1))
    assert fixtures.name.startswith('weight-loss-foundation-fixtures-')
    assert not fixtures.exists(), f'fixture root not cleaned: {fixtures}'
    assertion_errors = [line for line in log.splitlines() if 'IndependentInjectedFoundationFailure.swift:' in line and ': error:' in line]
    assert len(assertion_errors) == 1 and 'INDEPENDENT_PRODUCTDATA_FAILURE_CANARY' in assertion_errors[0], assertion_errors
    print('INJECTED_FAILURE_PROPAGATED_AND_BOTH_SCRATCH_ROOTS_REMOVED', scratch, fixtures, flush=True)
    print('ALL_DEPENDENCY_MUTATIONS_REJECTED_BEFORE_SUITES', flush=True)
finally:
    # This directory was created above and contains only a disposable repo copy.
    shutil.rmtree(WORK)
