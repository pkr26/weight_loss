import pathlib,subprocess,sys,uuid
from tree_snapshot import snapshot
source,worker,base,*prefix=sys.argv[1:]
parent=pathlib.Path(base)/('reset-device-mismatch-'+str(uuid.uuid4()));parent.mkdir()
def run(binary,*args):
 p=subprocess.run(prefix+[binary,*map(str,args)],capture_output=True,text=True,timeout=30)
 print(args[0],p.returncode,p.stdout.strip(),p.stderr.strip(),flush=True);assert p.returncode==0
 return p.stdout.strip()
repo=parent/'repository';normal=parent/'normal';wrong=parent/'wrong'
assert run(source,'seed-and-exit',repo)=='SEED_PROCESS_COMPLETED'
assert run(worker,'create',normal,repo)=='CREATED'
a,b=snapshot(normal),snapshot(repo)
assert run(worker,'inspect-device',normal,repo).startswith('ERROR|')
assert run(worker,'record-device',normal,repo).startswith('ERROR|')
assert snapshot(normal)==a and snapshot(repo)==b
assert run(worker,'create-device',wrong,repo)=='CREATED'
a,b=snapshot(wrong),snapshot(repo)
assert run(worker,'record-device',wrong,repo).startswith('ERROR|')
assert snapshot(wrong)==a and snapshot(repo)==b
print('DEVICE_MISMATCH_FAILS_WITHOUT_MUTATION',flush=True);print('TASK_ROOT',parent,flush=True)
