import pathlib,subprocess,sys
from tree_snapshot import snapshot
device,worker,toggle,parent=sys.argv[1:]
case=pathlib.Path(parent)/'normal';root=case/'journal';source=case/'repository';marker=root/'intent.active'
prefix=['xcrun','simctl','spawn',device]
p=subprocess.run(prefix+[toggle,str(marker)],capture_output=True,text=True,timeout=20)
print('TOGGLE',p.returncode,p.stdout.strip(),p.stderr.strip(),flush=True);assert p.returncode==0
if 'FRESH_BACKUP_EXCLUSION false' not in p.stdout:
 print('SKIPPED_EFFECTIVE_FLAG_NOT_FALSE',flush=True);sys.exit(0)
before,original=snapshot(root),snapshot(source)
for mode in ('inspect','record'):
 p=subprocess.run(prefix+[worker,mode,str(root),str(source)],capture_output=True,text=True,timeout=30)
 print(mode,p.returncode,p.stdout.strip(),p.stderr.strip(),flush=True)
 assert p.returncode==0 and p.stdout.startswith('ERROR|')
 assert snapshot(root)==before and snapshot(source)==original
print('FRESH_FALSE_ACTIVE_FLAG_REFUSED_AND_PRESERVED',flush=True)
