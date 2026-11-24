#!/usr/bin/env python3
import hashlib,json,os,pathlib,re,signal,subprocess,sys,time
root=pathlib.Path.cwd()
manifest=json.loads((root/'adapter-scope.json').read_text())
expected=set(manifest['expected_ids'])
pattern=re.compile(r'^.+_(?:RelationalOperatorReplacement|RemoveSideEffects|ChangeLogicalConnector|SwapTernary)_[0-9]+_[0-9]+_[0-9]+$')
keys=sorted(key for key in os.environ if pattern.fullmatch(key))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(name,value):(root/name).write_text(json.dumps(value,indent=2)+'\n')
def fail(message):
 print('ADAPTER_INFRASTRUCTURE_ERROR: '+message,flush=True);sys.exit(70)
def run_binary(binary):
 start=time.monotonic();timed_out=False
 process=subprocess.Popen([str(binary)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,start_new_session=True)
 try:output=process.communicate(timeout=30)[0]
 except subprocess.TimeoutExpired:
  timed_out=True;os.killpg(process.pid,signal.SIGKILL);output=process.communicate()[0]
 matches=re.findall(r'^Navigation checks: ([0-9]+) scenarios passed, ([0-9]+) assertions, ([0-9]+) failures$',output,re.M)
 fails=sum(line.startswith('FAIL:') for line in output.splitlines());kind='infrastructure_or_runtime_error'
 ambiguous_fixture_error=bool(re.search(r'required synthetic (?:receipt )?fixture unavailable',output))
 if not timed_out and not ambiguous_fixture_error and len(matches)==1 and int(matches[0][2])==fails:
  if process.returncode==0 and fails==0 and matches[0][0]==manifest['expected_baseline'][0]:kind='survived'
  elif process.returncode==1 and fails>0:kind='assertion_killed'
 sys.stdout.write(output)
 return {'exit_code':process.returncode,'timed_out':timed_out,'elapsed_seconds':time.monotonic()-start,'assertion_failure_lines':fails,'summary':list(matches[0]) if len(matches)==1 else None,'ambiguous_fixture_error':ambiguous_fixture_error,'strict_classification':kind,'output_sha256':hashlib.sha256(output.encode()).hexdigest()}
binary=root/'.adapter-build/out/Products/Debug/NavigationChecks'
if keys:
 if len(keys)!=1 or keys[0] not in expected or os.environ[keys[0]]!='YES':fail('unknown/multiple/invalid activation')
 metadata=json.loads((root/'adapter-materialization.json').read_text());baseline=json.loads((root/'adapter-baseline.json').read_text())
 if set(metadata['runtime_switch_ids'])!=expected:fail('materialization registry mismatch')
 if sha(binary)!=baseline['binary_sha256']:fail('compiled artifact changed')
 for path,record in metadata['sources'].items():
  if sha(root/path)!=record['sha256']:fail('instrumented source changed')
 before_sha=sha(binary)
 result=run_binary(binary)
 after_sha=sha(binary)
 if before_sha!=after_sha:result['strict_classification']='infrastructure_or_runtime_error'
 result.update({'activation_key':keys[0],'activation_value':os.environ[keys[0]],'binary':str(binary),'binary_sha256':before_sha,'binary_sha256_after_execution':after_sha,'binary_unchanged_after_execution':before_sha==after_sha})
 directory=root/'adapter-receipts';directory.mkdir(exist_ok=True);write('adapter-receipts/'+keys[0]+'.json',result)
 sys.exit(result['exit_code'] if not result['timed_out'] else 70)
sources={};actual=set()
for relative in manifest['source_paths']:
 path=root/relative;text=path.read_text();ids=set(re.findall(r'ProcessInfo\.processInfo\.environment\["([^"\n]+)"\]',text));actual.update(ids)
 sources[relative]={'sha256':sha(path),'runtime_switch_ids':sorted(ids),'runtime_switch_count':len(ids)}
write('adapter-materialization.json',{'sources':sources,'runtime_switch_ids':sorted(actual),'runtime_switch_count':len(actual),'expected_ids':sorted(expected),'missing_ids':sorted(expected-actual),'unexpected_ids':sorted(actual-expected)})
if actual!=expected:fail('not every declared point was emitted, or unexpected point emitted')
for relative,digest in manifest['unchanged_check_package_sha256'].items():
 if sha(root/relative)!=digest:fail('frozen checks/package changed')
command=['/usr/bin/swift','build','--scratch-path','.adapter-build','--product','NavigationChecks']
build=subprocess.run(command,check=False)
if build.returncode:fail('Swift build failed: '+str(build.returncode))
result=run_binary(binary)
result.update({'binary':str(binary),'binary_sha256':sha(binary),'activation_keys':keys,'scope':'Compiled five-file pure-model/receipt subset only; native/UI/whole-phase excluded'})
write('adapter-baseline.json',result)
if result['exit_code']!=0 or result['timed_out'] or result['summary']!=manifest['expected_baseline']:fail('unchanged baseline did not match freeze')
if '--stop-after-baseline' in sys.argv:
 print('QUALIFICATION_STOP_AFTER_BASELINE: intentional orchestration exit75, not an assertion kill',flush=True);sys.exit(75)
sys.exit(0)
