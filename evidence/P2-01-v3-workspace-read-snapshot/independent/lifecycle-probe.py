from pathlib import Path
import hashlib
import os
import re
import subprocess
import sys

scratch, worker = map(Path, sys.argv[1:3])
root = scratch / 'lifecycle-fixture'
root.mkdir()
locator = root / 'locator'
workspace = root / 'workspace'
store = workspace / 'storage' / 'store'
workspace_id = None


def fingerprint(directory):
    return {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in directory.iterdir() if path.is_file() and not path.is_symlink()}

for mode in ('create', 'reopen-empty', 'populate', 'reopen-replay', 'indeterminate', 'recover', 'fence', 'fenced-reopen'):
    if mode == 'fenced-reopen':
        before = fingerprint(store)
        assert 'GuestRepository.sqlite' in before
    result = subprocess.run([str(worker), mode, str(locator), str(workspace)],
                            check=True, capture_output=True, text=True, timeout=30)
    (scratch / f'{mode}.stdout').write_text(result.stdout)
    (scratch / f'{mode}.stderr').write_text(result.stderr)
    if mode == 'fenced-reopen':
        assert result.stdout == 'PASS fenced-reopen\n', result.stdout
        assert before == fingerprint(store), 'fenced reopen changed the original store'
    else:
        match = re.fullmatch(fr'PASS {mode} workspace=([0-9A-F-]{{36}})\n', result.stdout)
        assert match, result.stdout
        if workspace_id is None:
            workspace_id = match[1]
        assert match[1] == workspace_id, 'bound workspace changed across processes'
    print(result.stdout.strip())
print('PASS 8 separate processes retained one workspace binding and fenced reopen preserved the original store')
