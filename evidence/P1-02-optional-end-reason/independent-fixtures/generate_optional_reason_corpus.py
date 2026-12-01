"""Generate one byte-identical synthetic corpus for Swift and Python."""
import base64
import copy
import json
from pathlib import Path

source = Path('/Users/tim/Desktop/zero/weight_loss/Contracts/v1/fixtures')
out = Path('/tmp/optional-reason-independent-corpus')
out.mkdir(exist_ok=True)
base = json.loads((source / 'fast-end.json').read_text())
cases = []
def add(name, raw, accepted):
    cases.append({'name': name, 'raw': raw, 'accepted': accepted})
def encode(value): return json.dumps(value, separators=(',', ':'), ensure_ascii=False)
def variant(reason=None, present=False, extra=False, missing_end=False):
    item = copy.deepcopy(base)
    item['payload'].pop('end_reason', None)
    if present: item['payload']['end_reason'] = reason
    if extra: item['payload']['synthetic_extra'] = 1
    if missing_end: del item['payload']['end_at']
    return encode(item)

add('reason-absent', variant(), True)
for reason in ('goal', 'choseToEat', 'wellbeing', 'correction', 'other'):
    add('reason-' + reason, variant(reason, present=True), True)
for label, value in [('null', None), ('unknown', 'SYNTHETIC_UNREVIEWED_REASON'), ('case', 'Goal'), ('empty', ''),
                     ('boolean', True), ('integer', 7), ('array', []), ('object', {})]:
    add('invalid-' + label, variant(value, present=True), False)
add('extra-payload-key', variant(extra=True), False)
add('missing-end-at', variant(missing_end=True), False)
raw = variant('goal', present=True)
assert '"end_reason":"goal"' in raw and '"schema_version":1' in raw and '"revision":4' in raw
add('duplicate-escaped-reason', raw.replace('"end_reason":"goal"', '"end_reason":"goal","\\u0065nd_reason":"other"'), False)
add('duplicate-identical-reason', raw.replace('"end_reason":"goal"', '"end_reason":"goal","end_reason":"goal"'), False)
add('schema-decimal', raw.replace('"schema_version":1', '"schema_version":1.0'), False)
add('schema-bool', raw.replace('"schema_version":1', '"schema_version":true'), False)
add('schema-unknown', raw.replace('"schema_version":1', '"schema_version":2'), False)
add('revision-decimal', raw.replace('"revision":4', '"revision":4.0'), False)
add('revision-exponent', raw.replace('"revision":4', '"revision":4e0'), False)
add('revision-bool', raw.replace('"revision":4', '"revision":true'), False)
item = copy.deepcopy(base); item['synthetic_extra'] = 1; add('extra-root-key', encode(item), False)
item = copy.deepcopy(base); item['type'] = 'fast.start'; add('wrong-command-type', encode(item), False)
item = copy.deepcopy(base); item['payload']['end_at'] = '2026-11-14T16:00:00Z'; add('timestamp-missing-millis', encode(item), False)
add('nonobject-root', '[]', False)
for name in ('fast-end.json', 'fast-end-identical-retry.json', 'fast-end-local-dependency.json',
             'fast-end-no-reason.json', 'fast-end-no-reason-identical-retry.json'):
    add('fixture-' + name, (source / name).read_text(), True)
assert len(cases) == 33 and len({case['name'] for case in cases}) == len(cases)
(out / 'cases.json').write_text(json.dumps(cases, indent=2) + '\n')

lines = ['import DomainTypes', 'import Foundation', 'import XCTest', '',
         'final class IndependentSharedReasonCorpusTests: XCTestCase {',
         '    func testSharedWireCorpus() throws {',
         '        let cases: [(String, String, Bool)] = [']
for case in cases:
    encoded = base64.b64encode(case['raw'].encode()).decode()
    lines.append('            ("' + case['name'] + '", "' + encoded + '", ' + str(case['accepted']).lower() + '),')
lines += ['        ]', '        for (name, encoded, expected) in cases {',
          '            let data = try XCTUnwrap(Data(base64Encoded: encoded), name)',
          '            do { _ = try FastEndCommand.decodeJSON(data); XCTAssertTrue(expected, "unexpected accept: " + name) }',
          '            catch { XCTAssertFalse(expected, "unexpected reject: " + name); XCTAssertFalse(String(reflecting: error).contains("SYNTHETIC_UNREVIEWED_REASON")) }',
          '        }', '    }', '}', '']
(out / 'IndependentSharedReasonCorpusTests.swift').write_text('\n'.join(lines))
print('Generated', len(cases), 'shared synthetic wire cases in', out)
