import collections,hashlib,json,os,pathlib,re,shutil,subprocess
base=pathlib.Path(__file__).parent
repo=pathlib.Path('/Users/pradeepreddy/Desktop/weight_loss')
cwd=base/'full-quality46_mutated';evidence=repo/'evidence/P0-05-swift-mutation-repair'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def save(p,value):p.write_text(json.dumps(value,indent=2)+'\n')
run=read(base/'full-quality136.run.json');assert run['exit_code']==0
raw=read(base/'full-quality136.raw.json');manifest=read(cwd/'adapter-scope.json');expected=set(manifest['expected_ids'])
materialized=read(cwd/'adapter-materialization.json');assert set(materialized['runtime_switch_ids'])==expected
baseline=read(cwd/'adapter-baseline.json');binary=cwd/'.adapter-build/out/Products/Debug/NavigationChecks';assert sha(binary)==baseline['binary_sha256']
assert baseline['exit_code']==0 and baseline['summary']==manifest['expected_baseline'] and not baseline['activation_keys']
points={}
for file_report in raw['fileReports']:
 for applied in file_report['appliedOperators']:
  p=applied['mutationPoint'];q=p['position'];key='_'.join([pathlib.Path(p['filePath']).stem,p['mutationOperatorId'],str(q['line']),str(q['column']),str(q['utf8Offset'])]);assert key not in points;points[key]=applied
receipts={p.stem:read(p) for p in (cwd/'adapter-receipts').glob('*.json')}
assert set(points)==set(receipts)==expected and len(points)==136
logs_dir=evidence/'full-quality136.logs';receipts_dir=evidence/'full-quality136.receipts';logs_dir.mkdir(exist_ok=True);receipts_dir.mkdir(exist_ok=True)
rows=[]
for key in sorted(expected):
 receipt=receipts[key];point=points[key]['mutationPoint'];position=point['position'];log_name=point['mutationOperatorId']+' @ '+pathlib.Path(point['filePath']).name+'-'+str(position['line'])+'-'+str(position['column'])+'.log';found=list((base/'full-quality46/muter_logs').rglob(log_name));assert len(found)==1,(key,found)
 log=found[0];output=log.read_text();assert sha(log)==receipt['output_sha256'];assert receipt['activation_key']==key and receipt['activation_value']=='YES';assert receipt['binary_sha256']==receipt['binary_sha256_after_execution']==sha(binary) and receipt['binary_unchanged_after_execution']
 summaries=re.findall(r'^Navigation checks: ([0-9]+) scenarios passed, ([0-9]+) assertions, ([0-9]+) failures$',output,re.M);failures=sum(line.startswith('FAIL:') for line in output.splitlines());ambiguous=bool(re.search(r'required synthetic (?:receipt )?fixture unavailable',output));kind='infrastructure_or_runtime_error'
 if not receipt['timed_out'] and not ambiguous and len(summaries)==1 and int(summaries[0][2])==failures:
  if receipt['exit_code']==1 and failures>0:kind='assertion_killed'
  elif receipt['exit_code']==0 and failures==0 and summaries[0][0]==manifest['expected_baseline'][0]:kind='survived'
 assert kind==receipt['strict_classification'] and failures==receipt['assertion_failure_lines'] and ambiguous==receipt['ambiguous_fixture_error']
 shutil.copy2(log,logs_dir/(key+'.log'));shutil.copy2(cwd/'adapter-receipts'/(key+'.json'),receipts_dir/(key+'.json'))
 rows.append({'id':key,'source':pathlib.Path(point['filePath']).name,'position':position,'mutation_operator':point['mutationOperatorId'],'snapshot':points[key]['mutationSnapshot'],'raw_tool_outcome':points[key]['testSuiteOutcome'],'strict_classification':kind,'ambiguous_fixture_error':ambiguous,'timed_out':receipt['timed_out'],'exit_code':receipt['exit_code'],'assertion_failures':failures,'log_sha256':sha(log),'receipt_sha256':sha(cwd/'adapter-receipts'/(key+'.json'))})
env={k:v for k,v in os.environ.items() if not re.fullmatch(r'.+_(?:RelationalOperatorReplacement|RemoveSideEffects|ChangeLogicalConnector|SwapTernary)_[0-9]+_[0-9]+_[0-9]+',k)}
after=subprocess.run([str(binary)],cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=60);afterpath=evidence/'full-quality136.after-baseline.txt';afterpath.write_text(after.stdout)
assert after.returncode==0 and re.findall(r'^Navigation checks:.*$',after.stdout,re.M)==['Navigation checks: 46 scenarios passed, 80644 assertions, 0 failures'] and sha(binary)==baseline['binary_sha256']
frozen=read(base/'source-freeze.json');preserved={}
for group in ['compiled_model_persistence_source_sha256','compiled_cli_check_input_sha256','package_wrapper_sha256']:
 for path,digest in frozen[group].items():preserved[path]=sha(repo/path)==digest
assert all(preserved.values())
counts=collections.Counter(r['strict_classification'] for r in rows);by_source={}
for row in rows:
 source=by_source.setdefault(row['source'],{'total':0,'assertion_killed':0,'survived':0,'infrastructure_or_runtime_error':0});source['total']+=1;source[row['strict_classification']]+=1
report={'scope':'Frozen current46-scenario five-source compiled pure-model/receipt subset only; no nativeUI/whole-phase acceptance','tool_version':'upstream17 commit5c854098e61d1a093ef9c4e53a5ebc6de07b3a32 plus exact approved retained-AST and postorder patches; not official17','eligible_total':len(expected),'declared_emitted_reported_logged_receipted_ids_match':True,'source_or_operator_exclusions':[],'operators':'All four default Muter operators; coverage filter skipped','counts':dict(counts),'strict_assertion_kill_percent':100*counts['assertion_killed']/len(expected),'runtime_crashes':sum(row['exit_code']<0 for row in rows),'timeouts':sum(row['timed_out'] for row in rows),'ambiguous_fixture_results_not_killed':sum(row['ambiguous_fixture_error'] for row in rows),'raw_tool_claim':{'killed':raw['numberOfKilledMutants'],'total':raw['totalAppliedMutationOperators'],'not_accepted_as_strict_score':True},'per_source':by_source,'same_compiled_binary_sha256':sha(binary),'before_baseline':baseline,'after_baseline':{'command':[str(binary)],'exit_code':after.returncode,'summary':'Navigation checks: 46 scenarios passed, 80644 assertions, 0 failures','output_sha256':sha(afterpath)},'frozen_repository_inputs_preserved':preserved,'compiled_subset_numeric_threshold_strictly_above95':100*counts['assertion_killed']/len(expected)>95,'phase_gate_passed':False,'limitations':['Generic fixture-unavailable results remain ambiguous nonkills in denominator; no reinterpretation after this run.','This is a local patched-tool supported-operator result for five CLI-compilable source files, not the SwiftUI/iOS/native test/device/accessibility/process-relaunch surfaces.','iOS-only file-protection behavior is not established by macOS CLI assertions, regardless of lexical mutation coverage.'],'mutants':rows}
save(evidence/'full-quality136.strict.json',report)
for source,name in [(base/'full-quality136.raw.json','full-quality136.raw.json'),(base/'full-quality136.run.json','full-quality136.run.json'),(base/'full-quality136.stdout.txt','full-quality136.run.txt'),(cwd/'adapter-baseline.json','full-quality136.before-baseline.json'),(cwd/'adapter-materialization.json','full-quality136.materialization.json'),(cwd/'adapter-scope.json','full-quality136.scope.json'),(cwd/'muter.conf.yml','full-quality136.muter.conf.yml')]:shutil.copy2(source,evidence/name)
print(json.dumps({k:report[k] for k in ['eligible_total','counts','strict_assertion_kill_percent','runtime_crashes','timeouts','ambiguous_fixture_results_not_killed','compiled_subset_numeric_threshold_strictly_above95','phase_gate_passed']}))
