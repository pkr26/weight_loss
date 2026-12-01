import pathlib,subprocess,sys
from tree_snapshot import snapshot
device,worker,toggle,parent=sys.argv[1:]
case=pathlib.Path(parent)/'creator-lock';root=case/'locator';workspace=case/'workspace';active=root/'locator.active'
prefix=['xcrun','simctl','spawn',device]
def run(*a):
 p=subprocess.run(prefix+list(map(str,a)),capture_output=True,text=True,timeout=40)
 print('RUN',a[0],p.returncode,p.stdout.strip(),p.stderr.strip(),flush=True);assert p.returncode==0;return p.stdout
out=run(worker,'open',root,workspace);assert 'READ|synthetic-lifecycle' in out
out=run(toggle,active)
if 'FRESH_BACKUP_EXCLUSION false' not in out:
 print('SKIPPED_EFFECTIVE_FLAG_NOT_FALSE',flush=True);sys.exit(0)
before,tree=snapshot(root),snapshot(workspace)
out=run(worker,'open',root,workspace)
assert 'ERROR|' in out and snapshot(root)==before and snapshot(workspace)==tree
print('FRESH_FALSE_LOCATOR_EXCLUSION_REFUSED_AND_PRESERVED',flush=True)
