import copy, importlib.util, json, pathlib, sys
root=pathlib.Path(sys.argv[1]); out=root/'cases'; out.mkdir()
spec=importlib.util.spec_from_file_location('validator',root/'scripts/validate_contracts.py'); validator=importlib.util.module_from_spec(spec);spec.loader.exec_module(validator)
schema=json.loads((root/'Contracts/v1/service.schema.json').read_text()); sample=json.loads((root/'Contracts/v1/fixtures/fast-end.json').read_text()); definition=schema['$defs']['fast_end_command']; cases=[]
def add(name,obj):
 valid=not validator.validate(obj,definition,schema); path=out/(f'{len(cases):04d}.json');path.write_text(json.dumps(obj,separators=(',',':')));cases.append({'name':name,'file':path.name,'expected':valid})
def mutate(name,func):
 candidate=copy.deepcopy(sample);func(candidate);add(name,candidate)
for filename in ['fast-end.json','fast-end-identical-retry.json','fast-end-local-dependency.json']:
 add('fixture_'+filename,json.loads((root/'Contracts/v1/fixtures'/filename).read_text()))
for key in sample:
 mutate('missing_'+key,lambda d,k=key:d.pop(k))
 for value in [None,[],{}]: mutate('wrong_type_'+key+'_'+type(value).__name__,lambda d,k=key,v=value:d.__setitem__(k,v))
for key in ['command_id','device_id','account_generation','aggregate_id']:
 for i,value in enumerate(['not-a-uuid',sample[key].upper(),'3e1471aa-ce01-1df8-b3d0-ea80be764925','3e1471aa-ce01-4df8-73d0-ea80be764925','00000000-0000-0000-0000-000000000000',7]): mutate(f'{key}_invalid_{i}',lambda d,k=key,v=value:d.__setitem__(k,v))
for k,variants in [('type',['fast.start','FAST.END',True]),('aggregate_type',['meal','',False]),('schema_version',[0,2,True,1.0,'1'])]:
 for i,v in enumerate(variants):mutate(f'{k}_{i}',lambda d,k=k,v=v:d.__setitem__(k,v))
for i,v in enumerate([0,1,9223372036854775807,-1,9223372036854775808,True,1.0,'4',None]):mutate(f'revision_{i}',lambda d,v=v:d['precondition'].__setitem__('revision',v))
for i,p in enumerate([{}, {'kind':'revision'}, {'kind':'revision','revision':1,'extra':0}, {'kind':'after_command'}, {'kind':'after_command','command_id':sample['command_id']}, {'kind':'after_command','command_id':sample['command_id'],'extra':0}, {'kind':'unsupported','revision':1}, {'kind':'revision','revision':1,'command_id':sample['command_id']}]):mutate(f'precondition_{i}',lambda d,p=p:d.__setitem__('precondition',p))
for field in ['occurred_at','end_at']:
 for i,v in enumerate(['0000-01-01T00:00:00.000Z','0001-01-01T00:00:00.000Z','9999-12-31T23:59:59.999Z','2000-02-29T12:00:00.000Z','1900-02-29T12:00:00.000Z','2016-12-31T23:59:60.000Z','2026-01-01T00:00:00Z','2026-01-01T00:00:00.000+00:00','2026-01-01t00:00:00.000z']):
  mutate(f'{field}_{i}', lambda d,f=field,v=v: d.__setitem__(f,v) if f=='occurred_at' else d['payload'].__setitem__(f,v))
for i,v in enumerate(['goal','choseToEat','wellbeing','correction','other','chose_to_eat','',None,False]):mutate(f'end_reason_{i}',lambda d,v=v:d['payload'].__setitem__('end_reason',v))
for k in ['end_at','end_reason']:mutate('payload_missing_'+k,lambda d,k=k:d['payload'].pop(k))
mutate('payload_extra',lambda d:d['payload'].__setitem__('extra',0));mutate('root_extra',lambda d:d.__setitem__('owner_id','untrusted'))
(root/'manifest.json').write_text(json.dumps(cases,indent=2));print('Generated',len(cases),'cases:',sum(x['expected'] for x in cases),'valid,',sum(not x['expected'] for x in cases),'invalid')
