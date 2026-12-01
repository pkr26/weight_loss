import pathlib,subprocess,sys
from tree_snapshot import snapshot
device,worker,toggle,parent=sys.argv[1:]
root=pathlib.Path(parent)/'barrier-beforeApply'/'workspace';marker=root/'reset.active'
ready=(root/'workspace.version').read_text().splitlines()
workspace=next(x.split(':',1)[1] for x in ready if x.startswith('workspace:'))
prefix=['xcrun','simctl','spawn',device]
p=subprocess.run(prefix+[toggle,str(marker)],capture_output=True,text=True,timeout=20)
print('TOGGLE',p.returncode,p.stdout.strip(),p.stderr.strip(),flush=True);assert p.returncode==0
if 'FRESH_BACKUP_EXCLUSION false' not in p.stdout:
 print('SKIPPED_EFFECTIVE_FLAG_NOT_FALSE',flush=True);sys.exit(0)
before=snapshot(root)
p=subprocess.run(prefix+[worker,'open',str(root),workspace],capture_output=True,text=True,timeout=30)
print('OPEN',p.returncode,p.stdout.strip(),p.stderr.strip(),flush=True)
assert p.returncode==0 and 'ERROR|' in p.stdout and snapshot(root)==before
print('FRESH_FALSE_FENCE_FLAG_REFUSED_AND_PRESERVED',flush=True)
