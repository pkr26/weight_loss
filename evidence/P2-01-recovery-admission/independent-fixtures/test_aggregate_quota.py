import pathlib,subprocess,sys,uuid
from tree_snapshot import snapshot
source_worker, worker, parent, *prefix=sys.argv[1:]
base=pathlib.Path(parent)/('admission-quota-'+str(uuid.uuid4()));base.mkdir(mode=0o700)
source=base/'source';root=base/'root'
def run(binary,*args):
 p=subprocess.run(prefix+[binary,*map(str,args)],capture_output=True,text=True,timeout=60)
 print('RUN',args[0],p.returncode,p.stdout.strip(),p.stderr.strip(),flush=True)
 assert p.returncode==0
 return p.stdout
run(source_worker,'seed-and-exit',source)
size=sum((source/('GuestRepository.sqlite'+suffix)).stat().st_size for suffix in ('','-wal','-shm') if (source/('GuestRepository.sqlite'+suffix)).exists())
limit=2*size-1
assert 'ROOT_CREATED' in run(worker,'create-root',root,source,2,limit)
assert 'ADMITTED|' in run(worker,'admit',root,source,2,limit)
marker=next(root.glob('stage-*/complete.version'))
marker.write_bytes(b'complete:1\nbytes:1\n')
snapshot_dir=marker.parent/'snapshot'
actual=sum(p.stat().st_size for p in snapshot_dir.iterdir() if p.is_file())
print('ACTUAL_SNAPSHOT_BYTES',actual,'SOURCE_BYTES',size,'LIMIT',limit,flush=True)
assert actual+size>limit
before,old=snapshot(root),snapshot(source)
out=run(worker,'admit',root,source,2,limit)
assert 'capacityExceeded' in out and snapshot(root)==before and snapshot(source)==old
print('STAGE_CURRENT_SIZE_PREVENTS_UNDERREPORTED_CAPACITY_BYPASS',flush=True)
print('TASK_ROOT',base,flush=True)
