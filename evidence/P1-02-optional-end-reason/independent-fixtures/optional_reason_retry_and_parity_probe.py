"""Synthetic disposable mutation checks for both no-reason retry and bundle parity."""
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile

source = Path('/Users/tim/Desktop/zero/weight_loss')
def module(name, relative):
    spec = importlib.util.spec_from_file_location(name, source / relative)
    result = importlib.util.module_from_spec(spec); spec.loader.exec_module(result); return result
contracts = module('independent_contracts_retry', 'scripts/validate_contracts.py')
parity = module('independent_fixture_parity', 'scripts/check_fixture_parity.py')
canonical = Path('Contracts/v1/fixtures')
bundled = Path('frontend/Packages/ProductCore/Tests/DomainTypesTests/Fixtures')
names = ('fast-end.json', 'fast-end-identical-retry.json', 'fast-end-local-dependency.json',
         'fast-end-no-reason.json', 'fast-end-no-reason-identical-retry.json')
with tempfile.TemporaryDirectory(prefix='independent-optional-retry-') as temp:
    root = Path(temp)
    shutil.copytree(source / 'Contracts/v1', root / 'Contracts/v1')
    (root / bundled).mkdir(parents=True)
    for name in names: shutil.copyfile(source / bundled / name, root / bundled / name)
    assert contracts.validate_suite(root / 'Contracts/v1') == 19
    parity.check_parity(root)
    for name in ('fast-end-no-reason.json', 'fast-end-no-reason-identical-retry.json'):
        for location in (canonical, bundled):
            target = root / location / name
            original = target.read_bytes(); target.write_bytes(original + b'\n')
            json.loads(target.read_text())
            try: parity.check_parity(root); raise AssertionError('mismatched parity accepted')
            except parity.ParityError: print('BUNDLE_PARITY_REJECTED', location, name)
            target.write_bytes(original)
    for name in ('fast-end-identical-retry.json', 'fast-end-no-reason-identical-retry.json'):
        target = root / canonical / name
        original = target.read_bytes(); target.write_bytes(original + b'\n'); json.loads(target.read_text())
        try: contracts.validate_suite(root / 'Contracts/v1'); raise AssertionError('nonidentical retry accepted')
        except contracts.ContractError: print('NONIDENTICAL_RETRY_REJECTED', name)
        target.write_bytes(original)
    parity.check_parity(root)
    assert contracts.validate_suite(root / 'Contracts/v1') == 19
print('OPTIONAL_REASON_RETRY_AND_PARITY_NEGATIVES_PASSED')
