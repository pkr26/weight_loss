import importlib.util,json,pathlib
root=pathlib.Path('/tmp/p1-fast-end-independent.HvmHZy');manifest=json.loads((root/'manifest.json').read_text());spec=importlib.util.spec_from_file_location('validator',root/'scripts/validate_contracts.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v);schema=json.loads((root/'Contracts/v1/service.schema.json').read_text());sample=json.loads((root/'Contracts/v1/fixtures/fast-end.json').read_text());base=json.dumps(sample,separators=(',',':'))
def add(name,raw):
 document=json.loads(raw);expected=not v.validate(document,schema['$defs']['fast_end_command'],schema);path=root/'cases'/f'{len(manifest):04d}.json';path.write_text(raw);manifest.append({'name':name,'file':path.name,'expected':expected})
for name,old,new in [
 ('schema_exponent','"schema_version":1','"schema_version":1e0'),
 ('schema_exponent_plus','"schema_version":1','"schema_version":1E+0'),
 ('revision_exponent','"revision":4','"revision":4e0'),
 ('schema_duplicate_int_then_float','"schema_version":1','"schema_version":1,"schema_version":1.0'),
 ('schema_duplicate_float_then_int','"schema_version":1','"schema_version":1.0,"schema_version":1'),
 ('schema_duplicate_valid_then_future','"schema_version":1','"schema_version":1,"schema_version":2'),
 ('schema_duplicate_future_then_valid','"schema_version":1','"schema_version":2,"schema_version":1'),
 ('revision_duplicate_int_then_float','"revision":4','"revision":4,"revision":4.0'),
 ('revision_duplicate_float_then_int','"revision":4','"revision":4.0,"revision":4'),
 ('precondition_duplicate_valid_then_invalid','"precondition":{"kind":"revision","revision":4}','"precondition":{"kind":"revision","revision":4},"precondition":{"kind":"revision","revision":4.0}'),
 ('precondition_duplicate_invalid_then_valid','"precondition":{"kind":"revision","revision":4}','"precondition":{"kind":"revision","revision":4.0},"precondition":{"kind":"revision","revision":4}'),
 ('payload_duplicate_valid_then_invalid','"end_reason":"choseToEat"','"end_reason":"choseToEat","end_reason":"invalid"'),
 ('payload_duplicate_invalid_then_valid','"end_reason":"choseToEat"','"end_reason":"invalid","end_reason":"choseToEat"'),
 ('id_duplicate_valid_then_invalid','"device_id":"d9c44985-2825-49d8-92c1-eac60c19e09e"','"device_id":"d9c44985-2825-49d8-92c1-eac60c19e09e","device_id":"invalid"'),
 ('id_duplicate_invalid_then_valid','"device_id":"d9c44985-2825-49d8-92c1-eac60c19e09e"','"device_id":"invalid","device_id":"d9c44985-2825-49d8-92c1-eac60c19e09e"')]:
 assert base.count(old)==1,name;add(name,base.replace(old,new))
(root/'manifest.json').write_text(json.dumps(manifest,indent=2));print('total',len(manifest))
