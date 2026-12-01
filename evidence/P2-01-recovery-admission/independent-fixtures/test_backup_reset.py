import pathlib,subprocess,sys
from tree_snapshot import snapshot
device, worker, toggle, base_text = sys.argv[1:]
base=pathlib.Path(base_text)/'live-source'
root=base/'stage-root'; src=base/'source'; marker=next(root.glob('stage-*/complete.version'))
prefix=['xcrun','simctl','spawn',device]
p=subprocess.run(prefix+[toggle,str(marker)],text=True,capture_output=True,timeout=20)
print('TOGGLE',p.returncode,p.stdout,p.stderr,flush=True)
assert p.returncode==0
if 'FRESH_BACKUP_EXCLUSION false' not in p.stdout:
 print('SKIPPED: FRESH FLAG NOT FALSE',flush=True);sys.exit(0)
before, orig=snapshot(root),snapshot(src)
p=subprocess.run(prefix+[worker,'admit',str(root),str(src),'2','100000000'],text=True,capture_output=True,timeout=45)
print('ADMISSION',p.returncode,p.stdout,p.stderr,flush=True)
assert p.returncode == 0 and p.stdout.startswith('REFUSED|')
assert snapshot(root)==before and snapshot(src)==orig
print('FRESH_FALSE_COMPLETION_MARKER_REJECTED_AND_PRESERVED',flush=True)
