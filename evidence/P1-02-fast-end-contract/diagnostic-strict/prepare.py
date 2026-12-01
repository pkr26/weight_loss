import importlib.util,json,pathlib
root=pathlib.Path(__file__).parent;spec=importlib.util.spec_from_file_location('validator',root/'scripts/validate_contracts.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v);schema=json.loads((root/'Contracts/v1/service.schema.json').read_text());cases=json.loads((root/'manifest.json').read_text())
sample=json.loads((root/'Contracts/v1/fixtures/fast-end.json').read_text());base=json.dumps(sample,separators=(',',':'))
def add(name,data):
 f=f'{len(cases):04d}.json';(root/'cases'/f).write_bytes(data if isinstance(data,bytes) else data.encode());cases.append({'name':name,'file':f})
def replace(name,old,new):
 assert base.count(old)==1,name;add(name,base.replace(old,new))
replace('escaped_single_schema','"schema_version":1',r'"schema_\u0076ersion":1')
replace('escaped_duplicate_schema','"schema_version":1',r'"schema_version":1,"schema_\u0076ersion":1')
replace('same_duplicate_schema','"schema_version":1','"schema_version":1,"schema_version":1')
replace('escaped_duplicate_revision','"revision":4',r'"revision":4,"\u0072evision":4')
replace('nested_duplicate_array','"end_reason":"choseToEat"',r'"end_reason":"choseToEat","extra":[{"a":1,"\u0061":2}]')
replace('surrogate_pair_duplicate','"end_reason":"choseToEat"',r'"end_reason":"choseToEat","extra":{"😀":1,"\ud83d\ude00":2}')
replace('unicode_canonical_distinct','"end_reason":"choseToEat"',r'"end_reason":"choseToEat","extra":{"é":1,"e\u0301":2}')
replace('invalid_surrogate_key','"end_reason":"choseToEat"',r'"end_reason":"choseToEat","\ud800":2')
replace('json_nonfinite_NaN','"revision":4','"revision":NaN')
replace('json_nonfinite_Infinity','"revision":4','"revision":Infinity')
replace('json_overflow_pos','"revision":4','"revision":1e309')
replace('json_overflow_neg','"revision":4','"revision":-1e309')
replace('json_negative_zero','"revision":4','"revision":-0')
replace('json_float_negative_zero','"revision":4','"revision":-0.0')
replace('json_control_unescaped','"end_reason":"choseToEat"','"end_reason":"SECRET_CANARY\n"')
replace('unsafe_error_reason','"end_reason":"choseToEat"','"end_reason":"SECRET_CANARY"')
replace('extra_top_canary','"schema_version":1','"schema_version":1,"SECRET_CANARY":true')
replace('trailing_comma','"revision":4','"revision":4,')
for depth in [60,62,63,64,65,128]:replace(f'depth_{depth}','"revision":4','"revision":'+('['*depth)+'0'+(']'*depth))
add('invalid_utf8',base.replace('"end_reason":"choseToEat"','"end_reason":"INJECTBYTE"').encode().replace(b'INJECTBYTE',b'\xff'))
add('invalid_truncated',base[:-5]);add('top_level_array','[]')
for c in cases:
 raw=(root/'cases'/c['file']).read_bytes()
 try:
  doc=v.parse_wire_json(raw.decode('utf-8'));c['rawAccepted']=True;c['expected']=not v.validate(doc,schema['$defs']['fast_end_command'],schema)
 except (ValueError,TypeError,UnicodeError,RecursionError):c['rawAccepted']=False;c['expected']=False
(root/'manifest.json').write_text(json.dumps(cases,indent=2,ensure_ascii=False));print('Total cases',len(cases),'schema valid',sum(x['expected'] for x in cases),'raw rejected',sum(not x['rawAccepted'] for x in cases))
