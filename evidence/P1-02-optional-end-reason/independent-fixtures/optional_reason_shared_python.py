"""Evaluate the exact same raw corpus as the independent Swift tests."""
import importlib.util
import json
from pathlib import Path

root = Path('/Users/tim/Desktop/zero/weight_loss')
spec = importlib.util.spec_from_file_location('contracts_independent', root / 'scripts/validate_contracts.py')
contracts = importlib.util.module_from_spec(spec); spec.loader.exec_module(contracts)
schema = json.loads((root / 'Contracts/v1/service.schema.json').read_text())
cases = json.loads(Path('/tmp/optional-reason-independent-corpus/cases.json').read_text())
for case in cases:
    try:
        parsed = contracts.parse_wire_json(case['raw'].encode())
        accepted = not contracts.validate(parsed, schema['$defs']['fast_end_command'], schema)
    except contracts.ContractError:
        accepted = False
    print(case['name'], 'accepted' if accepted else 'rejected')
    assert accepted == case['accepted'], case['name']
print('PYTHON_AND_SWIFT_SHARED_CASE_EXPECTATIONS_VERIFIED', len(cases))
