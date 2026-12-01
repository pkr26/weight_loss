import pathlib,subprocess,sys,uuid
from tree_snapshot import snapshot
source,worker,base,*prefix=sys.argv[1:]
parent=pathlib.Path(base)/('locator-missing-workspace-'+str(uuid.uuid4()));parent.mkdir(mode=0o700)
root=parent/'locator';workspace=parent/'workspace';v2=parent/'GuestLocalRepositoryV2'
def run(binary,*args):
 p=subprocess.run(prefix+[binary,*map(str,args)],capture_output=True,text=True,timeout=45)
 print(args[0],p.returncode,p.stdout.strip(),p.stderr.strip(),flush=True);assert p.returncode==0
 return p.stdout
assert 'SEED_PROCESS_COMPLETED' in run(source,'seed-and-exit',v2)
assert 'SEEDED' in run(worker,'create',root,workspace)
aside=parent/'preserved-workspace';workspace.rename(aside)
before,tree,old=snapshot(root),snapshot(aside),snapshot(v2)
assert 'ERROR|' in run(worker,'open',root,workspace)
assert 'ERROR|' in run(worker,'create',root,workspace)
assert not workspace.exists() and snapshot(root)==before and snapshot(aside)==tree and snapshot(v2)==old
print('MISSING_WORKSPACE_NOT_RECREATED_AND_OTHER_COPIES_PRESERVED',flush=True)
print('TASK_ROOT',parent,flush=True)
