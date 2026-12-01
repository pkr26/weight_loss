import datetime, importlib.util, json, pathlib, re
root=pathlib.Path('/tmp/p1-time-verified.2KB2Ni')
spec=importlib.util.spec_from_file_location('contracts',root/'scripts/validate_contracts.py')
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
schema=json.loads((root/'Contracts/v1/service.schema.json').read_text())
instant=schema['$defs']['instant']
cases={
 '0000-01-01T00:00:00.000Z':False,
 '0001-01-01T00:00:00.000Z':True,
 '2016-12-31T23:59:59.999Z':True,
 '2016-12-31T23:59:60.000Z':False,
 '2000-02-29T23:59:59.999Z':True,
 '1900-02-29T23:59:59.999Z':False,
 '9999-12-31T23:59:59.999Z':True,
 '2026-01-01T00:00:00.000+00:00':False,
 '2026-01-01T00:00:00.00Z':False,
}
for value,expected in cases.items():
 pattern=bool(re.fullmatch(instant['pattern'],value))
 try: datetime.datetime.strptime(value,'%Y-%m-%dT%H:%M:%S.%fZ'); date_ok=True
 except ValueError: date_ok=False
 actual=not mod.validate(value,instant,schema)
 assert actual==expected and actual==(pattern and date_ok),(value,expected,pattern,date_ok,actual)
 print(value, 'ACCEPT' if actual else 'REJECT')
count=mod.validate_suite(root/'Contracts/v1')
assert count==17,count
print('Contract suite passed:',count,'fixtures')
