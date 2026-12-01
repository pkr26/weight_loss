"""Exercise the real parity CLI in task-owned disposable fixture trees."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

source = Path('/Users/tim/Desktop/zero/weight_loss')
names = ('fast-end.json', 'fast-end-identical-retry.json', 'fast-end-local-dependency.json')
canonical = Path('Contracts/v1/fixtures')
bundled = Path('frontend/Packages/ProductCore/Tests/DomainTypesTests/Fixtures')

with tempfile.TemporaryDirectory(prefix='independent-fixture-parity-') as directory:
    root = Path(directory)
    (root / 'scripts').mkdir()
    shutil.copyfile(source / 'scripts/check_fixture_parity.py', root / 'scripts/check_fixture_parity.py')
    for relative in (canonical, bundled):
        (root / relative).mkdir(parents=True)
        for name in names: shutil.copyfile(source / relative / name, root / relative / name)
    def guard(label, expected):
        p = subprocess.run(['/usr/bin/python3', '-I', '-B', str(root / 'scripts/check_fixture_parity.py')], capture_output=True, text=True, timeout=20)
        print(label, 'exit', p.returncode, p.stdout.strip(), p.stderr.strip(), flush=True)
        assert p.returncode == expected
    guard('baseline', 0)
    for name in names:
        for relative in (canonical, bundled):
            item = root / relative / name
            initial = item.read_bytes()
            item.write_bytes(initial + b'\n')
            json.loads(item.read_text())  # Mutation preserves valid JSON.
            guard('changed-' + relative.name + '-' + name, 1)
            item.write_bytes(initial)
            item.unlink()
            guard('missing-' + relative.name + '-' + name, 1)
            item.write_bytes(initial)
    extra = root / bundled / 'unexpected.json'; extra.write_text('{}')
    guard('unexpected-extra', 1); extra.unlink()
    item = root / bundled / names[0]; item.unlink(); item.symlink_to(root / canonical / names[0])
    guard('bundled-symlink', 1); item.unlink(); shutil.copyfile(root / canonical / names[0], item)
    item = root / canonical / names[0]; original = item.read_bytes(); item.unlink(); item.symlink_to(root / bundled / names[0])
    guard('canonical-symlink', 1); item.unlink(); item.write_bytes(original)
    guard('restored', 0)
    for name in names:
        actual = hashlib.sha256((root / bundled / name).read_bytes()).hexdigest()
        assert actual == hashlib.sha256((source / canonical / name).read_bytes()).hexdigest()
        print('HASH', name, actual, flush=True)
print('ALL_DISPOSABLE_GUARD_CHECKS_PASSED', flush=True)
