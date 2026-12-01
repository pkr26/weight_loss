import pathlib,subprocess,sys,uuid
from tree_snapshot import snapshot
legacy,worker,base,*prefix=sys.argv[1:]
parent=pathlib.Path(base)/('v3-status-corruption-'+str(uuid.uuid4()));parent.mkdir()
def run(binary,*args):
 p=subprocess.run(prefix+[binary,*map(str,args)],capture_output=True,text=True,timeout=40)
 print('RUN',args[0],p.returncode,p.stdout.strip(),p.stderr.strip(),flush=True);assert p.returncode==0;return p.stdout
for kind in ('missing-locator','active-v1','repository-mismatch','repository-extra'):
 d=parent/kind;d.mkdir();l=d/'locator';w=d/'workspace';v=d/'v2'
 assert 'SEED_PROCESS_COMPLETED' in run(legacy,'seed-and-exit',v)
 assert 'CREATED|' in run(worker,'create',l,w)
 if kind=='missing-locator': l.rename(d/'preserved-locator')
 elif kind=='active-v1':
  assert 'RESET_COMMITTED' in run(worker,'reset',l,w)
  p=w/'reset.active';x=p.read_bytes();assert b'00000000-0000-4000-8000-00000000004d' in x
  p.write_bytes(x.replace(b'00000000-0000-4000-8000-00000000004d',b'123e4567-e89b-12d3-a456-426614174000'))
 elif kind=='repository-mismatch':
  p=w/'storage'/'store'/'repository.version';x=p.read_bytes();assert b'device:00000000-0000-4000-8000-000000000002' in x
  p.write_bytes(x.replace(b'device:00000000-0000-4000-8000-000000000002',b'device:00000000-0000-4000-8000-000000000009'))
 else:(w/'storage'/'store'/'unknown').write_bytes(b'unknown')
 before=snapshot(d);assert 'ERROR|' in run(worker,'status',l,w);assert snapshot(d)==before
 print('CORRUPTION_REFUSED_AND_PRESERVED',kind,flush=True)
print('TASK_ROOT',parent,flush=True)
