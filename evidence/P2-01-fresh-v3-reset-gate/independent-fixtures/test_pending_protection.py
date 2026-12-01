import pathlib,subprocess,sys,uuid
from tree_snapshot import snapshot
worker,base,*prefix=sys.argv[1:]
parent=pathlib.Path(base)/('v3-pending-protection-'+str(uuid.uuid4()));parent.mkdir();root=parent/'workspace'
def run(*args):
 p=subprocess.run(prefix+[worker,*map(str,args)],capture_output=True,text=True,timeout=30)
 print(args[0],p.returncode,p.stdout.strip(),p.stderr.strip(),flush=True);assert p.returncode==0
 return p.stdout.strip()
a=run('create',root);assert 'SEEDED' in a
wid=next(x.split('|')[1] for x in a.splitlines() if x.startswith('IDENTITY|'))
b=run('reject-pending',root,wid)
assert 'EMPTY_PROTECTED_PENDING' in b and 'ERROR|indeterminate' in b,b
assert (root/'reset.pending').read_bytes()==b''
before=snapshot(root);assert 'ERROR|uncertain' in run('open',root,wid);assert snapshot(root)==before
print('PROTECTION_FAILURE_PRECEDES_PENDING_CONTENT',flush=True);print('TASK_ROOT',parent,flush=True)
