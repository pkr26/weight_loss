"""Independent Python schema/lexical matrix on synthetic fast.end commands."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path

root = Path('/Users/tim/Desktop/zero/weight_loss')
spec = importlib.util.spec_from_file_location('independent_contracts', root / 'scripts/validate_contracts.py')
contracts = importlib.util.module_from_spec(spec)
spec.loader.exec_module(contracts)
schema = json.loads((root / 'Contracts/v1/service.schema.json').read_text())
fixture_dir = root / 'Contracts/v1/fixtures'
base = json.loads((fixture_dir / 'fast-end.json').read_text())
expected_reasons = ('goal', 'choseToEat', 'wellbeing', 'correction', 'other')
payload_definition = schema['$defs']['fast_end_command']['properties']['payload']
assert payload_definition['required'] == ['end_at']
assert payload_definition['additionalProperties'] is False
assert payload_definition['properties']['end_reason']['enum'] == list(expected_reasons)
manifest = json.loads((root / 'Contracts/v1/manifest.json').read_text())
openapi = json.loads((root / 'Contracts/v1/openapi.json').read_text())
assert manifest['contract_version'] == '0.4.0' == openapi['info']['version']
assert schema['title'].endswith(' 0.4.0')
print('PROFILE_AND_OPTIONAL_NON_NULL_ENUM_SHAPE_VERIFIED', flush=True)

def valid(raw):
    try:
        value = contracts.parse_wire_json(raw)
        return not contracts.validate(value, schema['$defs']['fast_end_command'], schema)
    except contracts.ContractError:
        return False

def check(label, raw, expected):
    actual = valid(raw)
    print(label, 'accepted' if actual else 'rejected', flush=True)
    assert actual == expected, label

def modified(reason='absent', *, extra=False, missing_end=False):
    item = copy.deepcopy(base)
    item['payload'].pop('end_reason', None)
    if reason != 'absent': item['payload']['end_reason'] = reason
    if extra: item['payload']['unknown_synthetic'] = 1
    if missing_end: del item['payload']['end_at']
    return json.dumps(item, separators=(',', ':'))

check('reason-absent', modified(), True)
for reason in expected_reasons: check('valid-' + reason, modified(reason), True)
for label, reason in [('null', None), ('unknown', 'synthetic-unknown'), ('case', 'Goal'),
                      ('empty', ''), ('boolean', True), ('integer', 7), ('array', []), ('object', {})]:
    check('invalid-' + label, modified(reason), False)
check('extra-payload-key', modified(extra=True), False)
check('missing-end-at', modified(missing_end=True), False)
raw = modified('goal')
assert '"end_reason":"goal"' in raw
check('duplicate-escaped-reason', raw.replace('"end_reason":"goal"', '"end_reason":"goal","\\u0065nd_reason":"other"'), False)
assert '"schema_version":1' in raw and '"revision":4' in raw
check('schema-version-decimal-token', raw.replace('"schema_version":1', '"schema_version":1.0'), False)
check('revision-exponent-token', raw.replace('"revision":4', '"revision":4e0'), False)
for name in ('fast-end.json', 'fast-end-identical-retry.json', 'fast-end-local-dependency.json',
             'fast-end-no-reason.json', 'fast-end-no-reason-identical-retry.json'):
    check('fixture-' + name, (fixture_dir / name).read_bytes(), True)
assert (fixture_dir / 'fast-end.json').read_bytes() == (fixture_dir / 'fast-end-identical-retry.json').read_bytes()
assert (fixture_dir / 'fast-end-no-reason.json').read_bytes() == (fixture_dir / 'fast-end-no-reason-identical-retry.json').read_bytes()
previous = {'fast-end.json': 'dfe0bba8749f41b54c6b6bbb0248fe61b5744ae871f4c6fcc0c0c433f7b2bd0a',
            'fast-end-identical-retry.json': 'dfe0bba8749f41b54c6b6bbb0248fe61b5744ae871f4c6fcc0c0c433f7b2bd0a',
            'fast-end-local-dependency.json': '0f505ac4efc021cf35044609a20d45a2c883c714f6c25e4bd04c192b2a60ce1c'}
for name, digest in previous.items(): assert hashlib.sha256((fixture_dir / name).read_bytes()).hexdigest() == digest
no_reason = json.loads((fixture_dir / 'fast-end-no-reason.json').read_text())
assert 'end_reason' not in no_reason['payload'] and no_reason['command_id'] != base['command_id']
print('PYTHON_SCHEMA_AND_STRICT_LEXICAL_MATRIX_PASSED', flush=True)
