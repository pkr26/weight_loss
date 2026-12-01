import importlib.util,json,pathlib,traceback
from unittest.mock import patch
root=pathlib.Path(__file__).parent;spec=importlib.util.spec_from_file_location('v',root/'scripts/validate_contracts.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
shared=root/'backend/supabase/functions/_shared';old=json.loads((root/'old-matrix.json').read_text());cases=[]
for c in old:
 raw=(shared/'cases'/c['file']).read_bytes()
 try:v.parse_wire_json(raw);accepted=True
 except (ValueError,TypeError,UnicodeError,RecursionError):accepted=False
 if c['name'] in ['depth_63','depth_64','depth_65','depth_128']:
  assert accepted, c['name'];accepted=False
 cases.append({'name':c['name'],'file':c['file'],'expected':accepted})
for length in (310,1023,1024,1025):
 for prefix in ('','-'):
  name=f'integer_{length}_'+('negative' if prefix else 'positive');file=f'extra-{len(cases):04d}.json';raw=(prefix+'9'*length).encode();(shared/'cases'/file).write_bytes(raw)
  try:result=v.parse_wire_json(raw);accepted=True;assert result==(-1 if prefix else 1)*(10**length-1)
  except (ValueError,TypeError):accepted=False
  assert accepted==(length<=1024),name
  cases.append({'name':name,'file':file,'expected':accepted})
shared.joinpath('raw-matrix.json').write_text(json.dumps(cases,indent=2))
print('Cross-runtime raw matrix:',len(cases),'cases, valid:',sum(c['expected'] for c in cases),'invalid:',sum(not c['expected'] for c in cases))
# Simulate an interpreter which forbids string-to-int conversions >640 digits.
# Host Python 3.9 has no sys.set_int_max_str_digits, so this is not a 3.11 runtime test.
import builtins
original=builtins.int
calls=[]
def guarded_int(value,*args,**kwargs):
 if isinstance(value,(str,bytes)):
  calls.append(len(value))
  if len(value)>640:raise ValueError('simulated interpreter limit')
 return original(value,*args,**kwargs)
with patch.object(v,'int',guarded_int,create=True):
 result=v.parse_wire_json(('9'*1024).encode());assert result==10**1024-1
print('Simulated 640-digit conversion limit: passed; largest int chunk:',max(calls))
for raw,expected in [(b'{"x":"\\ud800"}',False),(b'{"\\udc00":1}',False),(b'{"x":["\\ud800"]}',False),(b'{"x":"\\ud83d\\ude00"}',True),('{"é":1,"e\\u0301":2}'.encode(),True),(b'{"x":1,"\\u0078":2}',False),(b'{"v":1e309}',False),(b'{"v":-1e309}',False),(b'9223372036854775807',True)]:
 try:v.parse_wire_json(raw);actual=True
 except (ValueError,TypeError,UnicodeError):actual=False
 assert actual==expected,(repr(raw),actual,expected)
print('Python surrogate, duplicate, finite exponent and Int64 max checks: passed')
print('Fixture suite:',v.validate_suite(root/'Contracts/v1'))
