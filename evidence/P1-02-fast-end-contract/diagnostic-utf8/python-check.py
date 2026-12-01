import importlib.util,json,pathlib,sys
root=pathlib.Path(__file__).parent
spec=importlib.util.spec_from_file_location('v',root/'scripts/validate_contracts.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
schema=json.loads((root/'Contracts/v1/service.schema.json').read_text());cases=json.loads((root/'manifest.json').read_text());failures=[]
for c in cases:
 raw=(root/'cases'/c['file']).read_bytes()
 try:
  doc=v.parse_wire_json(raw.decode('utf-8'));errors=v.validate(doc,schema['$defs']['fast_end_command'],schema);valid=not errors
  if 'SECRET_CANARY' in str(errors):failures.append(c['name']+': schema error leaks')
 except (ValueError,TypeError,UnicodeError,RecursionError) as e:
  valid=False
  if 'SECRET_CANARY' in str(e) or 'SECRET_CANARY' in repr(e):failures.append(c['name']+': parse error leaks')
 if valid!=c['expected']:failures.append(c['name']+': classification mismatch')
print('strict Python cases:',len(cases),'failures:',len(failures));print('safe fixture suite:',v.validate_suite(root/'Contracts/v1'))
for val in ['1e309','-1e309','NaN','Infinity','-Infinity']:
 try:v.parse_wire_json(val);failures.append('nonfinite accepted '+val)
 except ValueError:pass
print('nonfinite and diagnostics:', 'PASS' if not failures else 'FAIL', failures)
if failures:sys.exit(1)
