"""End-to-end parity failure with a disposable copy; real repo is read-only."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

source = Path('/Users/tim/Desktop/zero/weight_loss')
canonical = Path('Contracts/v1/fixtures/fast-end.json')
bundled = Path('frontend/Packages/ProductCore/Tests/DomainTypesTests/Fixtures/fast-end.json')
before = {str(p): hashlib.sha256((source / p).read_bytes()).hexdigest() for p in (canonical, bundled)}
with tempfile.TemporaryDirectory(prefix='independent-fixture-offline-') as directory:
    root = Path(directory) / 'repo'
    shutil.copytree(source, root, symlinks=True, ignore=shutil.ignore_patterns('.git', '.build', '.DS_Store'))
    item = root / bundled
    item.write_bytes(item.read_bytes() + b'\n')
    json.loads(item.read_text())
    p = subprocess.run(['/usr/bin/python3', '-I', '-B', 'scripts/check_foundation.py'], cwd=root,
                       capture_output=True, text=True, timeout=300)
    output = p.stdout + p.stderr
    Path('/tmp/wl-fixture-independent-offline-failure.log').write_text(output)
    print('mutated disposable bundle offline exit', p.returncode, flush=True)
    assert p.returncode == 1 and '== Bundled fixture parity ==' in output
    assert 'FAIL: Bundled fixture parity' in output and '== ProductCore ==' not in output
    print('MUTATED_VALID_JSON_REJECTED_BEFORE_PRODUCTCORE', flush=True)
after = {str(p): hashlib.sha256((source / p).read_bytes()).hexdigest() for p in (canonical, bundled)}
assert before == after
print('REAL_REPOSITORY_FIXTURES_UNCHANGED', before, flush=True)
