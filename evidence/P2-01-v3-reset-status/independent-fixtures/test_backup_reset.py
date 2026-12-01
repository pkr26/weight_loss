import pathlib,subprocess,sys
from tree_snapshot import snapshot
device,worker,toggle,base=sys.argv[1:]
d=pathlib.Path(base)/'normal';l=d/'locator';w=d/'workspace';marker=w/'reset.active'
prefix=['xcrun','simctl','spawn',device]
def run(*a):
 p=subprocess.run(prefix+list(map(str,a)),capture_output=True,text=True,timeout=30)
 print('RUN',a[0],p.returncode,p.stdout.strip(),p.stderr.strip(),flush=True);assert p.returncode==0
 return p.stdout
assert 'recorded(operationID:' in run(worker,'status',l,w)
out=run(toggle,marker)
if 'FRESH_BACKUP_EXCLUSION false' not in out:
 print('SKIP_EFFECTIVE_FLAG_NOT_FALSE',flush=True);sys.exit(0)
before=snapshot(d);assert 'ERROR|' in run(worker,'status',l,w);assert snapshot(d)==before
print('FRESH_FALSE_MARKER_EXCLUSION_REFUSED_WITHOUT_MUTATION',flush=True)
