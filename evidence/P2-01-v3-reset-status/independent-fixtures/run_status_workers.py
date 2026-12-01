"""Independent read-only status tests using isolated synthetic processes."""
import os,pathlib,subprocess,sys,uuid
from tree_snapshot import snapshot
legacy,worker,base,*prefix=sys.argv[1:]
parent=pathlib.Path(base)/('independent-v3-status-'+str(uuid.uuid4()));parent.mkdir(mode=0o700)
def cmd(binary,*args):return prefix+[binary,*map(str,args)]
def run(binary,*args):
 p=subprocess.run(cmd(binary,*args),capture_output=True,text=True,timeout=60)
 print('RUN',args[0],p.returncode,p.stdout.strip(),p.stderr.strip(),flush=True)
 assert p.returncode==0,(args,p.returncode,p.stdout,p.stderr)
 return p.stdout.strip()
def case(name):
 d=parent/name;d.mkdir(mode=0o700);return d,d/'locator',d/'workspace',d/'GuestLocalRepositoryV2'
def create(d,l,w,v):
 assert 'SEED_PROCESS_COMPLETED' in run(legacy,'seed-and-exit',v)
 assert 'CREATED|' in run(worker,'create',l,w)
 # An unrelated unknown/possibly sole recovery copy cannot be cleaned or touched.
 recovery=d/'RecoveryAdmissionV1';recovery.mkdir();(recovery/'unknown-copy').write_bytes(b'protected synthetic sole copy sentinel')
def status(mode,l,w):return run(worker,mode,l,w)
def unchanged_status(d,l,w,mode,expected):
 before=snapshot(d);out=status(mode,l,w);assert expected in out,out;assert snapshot(d)==before
 return out

d,l,w,v=case('normal');create(d,l,w,v)
for _ in range(2):unchanged_status(d,l,w,'status','noIntentMarkerObserved')
unchanged_status(d,l,w,'reject-repository','ERROR|')
unchanged_status(d,l,w,'status-foreign-device','ERROR|')
# The prior no-intent observation is stale once a later process records intent.
assert 'RESET_COMMITTED' in run(worker,'reset',l,w)
unchanged_status(d,l,w,'status','recorded(operationID: 00000000-0000-4000-8000-00000000004D)')
unchanged_status(d,l,w,'reject-active','ERROR|')
before=snapshot(d);assert 'ERROR|fenced' in run(worker,'open',l,w);assert snapshot(d)==before
print('STATUS_OBSERVATION_STALE_AFTER_RESET_AND_NO_DATA_CHANGE',flush=True)

# Live repository owner, even with its actor reference dropped, retains process
# lifetime leases. Once the process exits the observation can succeed.
for mode in ('hold-owner','drop-owner'):
 d,l,w,v=case(mode);assert 'SEED_PROCESS_COMPLETED' in run(legacy,'seed-and-exit',v)
 p=subprocess.Popen(cmd(worker,mode,l,w),stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
 first=p.stdout.readline().strip();second=p.stdout.readline().strip()
 print('OWNER',first,second,flush=True);assert first.startswith('CREATED|') and ('OWNER_HELD' in second or 'ACTOR_RELEASED_LEASE_HELD' in second)
 before=snapshot(d);out=status('status',l,w);assert 'ERROR|busy' in out and snapshot(d)==before
 out,err=p.communicate(timeout=35);print('OWNER_EXIT',p.returncode,out.strip(),err.strip(),flush=True);assert p.returncode==0
 unchanged_status(d,l,w,'status','noIntentMarkerObserved')
 print('STATUS_BUSY_UNTIL_OWNER_PROCESS_EXIT',mode,flush=True)

# Status locks themselves are exclusive, held through observation and released
# upon normal return and SIGKILL. The worker returns no cleanup capability.
for point in ('afterLocatorLock','afterOwnerLock','afterRepositoryLock'):
 d,l,w,v=case('lock-'+point);create(d,l,w,v)
 p=subprocess.Popen(cmd(worker,'hold-status-'+point,l,w),stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
 line=p.stdout.readline().strip();print('STATUS_HOLDER',line,flush=True);assert line=='STATUS_LOCK|'+point
 before=snapshot(d);assert 'ERROR|busy' in status('status',l,w);assert snapshot(d)==before
 out,err=p.communicate(timeout=35);print('HOLDER_EXIT',p.returncode,out.strip(),err.strip(),flush=True)
 assert p.returncode==0 and 'noIntentMarkerObserved' in out;assert snapshot(d)==before
 crash=subprocess.run(cmd(worker,'crash-status-'+point,l,w),capture_output=True,text=True,timeout=25)
 print('STATUS_SIGKILL',point,crash.returncode,crash.stdout.strip(),crash.stderr.strip(),flush=True)
 assert crash.returncode!=0 and 'STATUS_LOCK|'+point in crash.stdout
 unchanged_status(d,l,w,'status','noIntentMarkerObserved')
 print('READ_LOCK_CRASH_RELEASED_WITHOUT_MUTATION',point,flush=True)

# A reset owner killed after each publication boundary leaves status reporting
# pending vs recorded according to actual marker state. Original store stays put.
for point in ('afterPendingCreation','afterPendingWrite','afterPendingSync','afterRename','afterDirectorySync'):
 d,l,w,v=case('reset-crash-'+point);create(d,l,w,v)
 p=subprocess.run(cmd(worker,'crash-reset-'+point,l,w),capture_output=True,text=True,timeout=45)
 print('RESET_SIGKILL',point,p.returncode,p.stdout.strip(),p.stderr.strip(),flush=True)
 assert p.returncode!=0 and 'RESET_BOUNDARY|'+point in p.stdout
 expected='recorded(operationID:' if point in ('afterRename','afterDirectorySync') else 'pendingNeedsReview'
 unchanged_status(d,l,w,'status',expected)
 print('RESET_STATUS_AFTER_PROCESS_DEATH',point,flush=True)

for kind in ('both-markers','corrupt-active','unknown','missing-workspace','foreign-workspace','missing-store','store-symlink','locator-hardlink','future-locator'):
 d,l,w,v=case('tamper-'+kind);create(d,l,w,v);outside=d/'outside'
 if kind in ('both-markers','corrupt-active'):
  assert 'RESET_COMMITTED' in run(worker,'reset',l,w)
  if kind=='both-markers':(w/'reset.pending').write_bytes(b'synthetic pending')
  else:(w/'reset.active').write_bytes(b'bad')
 elif kind=='unknown':(w/'unknown').write_bytes(b'unknown')
 elif kind=='missing-workspace':w.rename(d/'preserved-workspace')
 elif kind=='foreign-workspace':
  p=w/'workspace.version';p.write_bytes(p.read_bytes().replace(b'device:00000000-0000-4000-8000-000000000002',b'device:00000000-0000-4000-8000-000000000009'))
 elif kind=='missing-store':(w/'storage'/'store').rename(d/'preserved-store')
 elif kind=='store-symlink':
  p=w/'storage'/'store'/'GuestRepository.sqlite';p.rename(outside);p.symlink_to(outside)
 elif kind=='locator-hardlink':
  p=l/'locator.active';p.unlink();outside.write_bytes(b'outside synthetic sentinel');os.link(outside,p)
 elif kind=='future-locator':
  p=l/'locator.active';p.write_bytes(p.read_bytes().replace(b'locator:1',b'locator:9'))
 before=snapshot(d);out=status('status',l,w);assert 'ERROR|' in out,out;assert snapshot(d)==before
 if kind=='locator-hardlink':assert outside.read_bytes()==b'outside synthetic sentinel'
 print('UNSAFE_STATE_REFUSED_UNCHANGED',kind,flush=True)

print('TASK_ROOT',parent,flush=True)
