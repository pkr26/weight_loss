import importlib.util,json,pathlib,sys,traceback
root=pathlib.Path(__file__).parent
spec=importlib.util.spec_from_file_location('v',root/'scripts/validate_contracts.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
schema=json.loads((root/'Contracts/v1/service.schema.json').read_text());cases=json.loads((root/'manifest.json').read_text());failures=[];canaries=0
for c in cases:
 raw=(root/'cases'/c['file']).read_bytes()
 try:
  doc=v.parse_wire_json(raw);errors=v.validate(doc,schema['$defs']['fast_end_command'],schema);valid=not errors
  if 'SECRET_CANARY' in str(errors):failures.append(c['name']+': schema error leaks')
 except (ValueError,TypeError,UnicodeError,RecursionError) as e:
  valid=False
  if b'SECRET_CANARY' in raw:
   canaries+=1
   diagnostic='\n'.join([str(e),repr(e),''.join(traceback.format_exception(type(e), e, e.__traceback__)),str(e.__cause__),str(e.__context__)])
   if 'SECRET_CANARY' in diagnostic:failures.append(c['name']+': error or chain leaks')
   if isinstance(e,v.ContractError) and (e.__cause__ is not None or e.__context__ is not None):failures.append(c['name']+': retained exception chain')
 if valid!=c['expected']:failures.append(c['name']+': classification mismatch')
print('strict Python cases:',len(cases),'canary error paths:',canaries,'failures:',len(failures));print('fixture suite:',v.validate_suite(root/'Contracts/v1'))
for val in [b'1e309',b'-1e309',b'NaN',b'Infinity',b'-Infinity']:
 try:v.parse_wire_json(val);failures.append('nonfinite accepted')
 except ValueError:pass
print('nonfinite, exception diagnostics and chains:', 'PASS' if not failures else 'FAIL', failures)
if failures:sys.exit(1)
