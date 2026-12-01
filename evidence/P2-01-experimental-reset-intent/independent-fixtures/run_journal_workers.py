"""Independent synthetic journal tests, using separate worker processes."""
import os,pathlib,subprocess,sys,uuid
from tree_snapshot import snapshot
source_worker, worker, parent_text, *prefix = sys.argv[1:]
parent=pathlib.Path(parent_text)/('independent-reset-intent-'+str(uuid.uuid4()));parent.mkdir(mode=0o700)
def command(binary,*args): return prefix+[binary,*map(str,args)]
def run(binary,*args):
 p=subprocess.run(command(binary,*args),capture_output=True,text=True,timeout=60)
 print('RUN',args[0],p.returncode,p.stdout.strip(),p.stderr.strip(),flush=True)
 assert p.returncode == 0, (args,p.returncode,p.stdout,p.stderr)
 return p.stdout.strip()
def start(binary,*args):
 p=subprocess.Popen(command(binary,*args),stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
 line=p.stdout.readline().strip();print('START',args[0],line,flush=True);return p,line
def finish(p):
 out,err=p.communicate(timeout=45);print('FINISH',p.returncode,out.strip(),err.strip(),flush=True);assert p.returncode==0
def paths(label):
 d=parent/label;d.mkdir(mode=0o700);return d/'journal',d/'repository'
def seed(repo): assert 'SEED_PROCESS_COMPLETED' in run(source_worker,'seed-and-exit',repo)
def journal(mode,j,r): return run(worker,mode,j,r)
def expect_error(text): assert text.startswith('ERROR|'), text

j,r=paths('missing');seed(r)
expect_error(journal('inspect',j,r));expect_error(journal('record',j,r))
assert not j.exists();print('MISSING_JOURNAL_NEVER_CREATED',flush=True)

j,r=paths('normal');seed(r);assert journal('create',j,r)=='CREATED'
assert 'notRecorded' in journal('inspect',j,r)
prior=snapshot(j)
for mode in ('record-zero','record-v1','record-bad-variant'):
 expect_error(journal(mode,j,r));assert snapshot(j)==prior
assert 'recorded' in journal('record',j,r)
current=snapshot(j);assert 'recorded' in journal('inspect',j,r)
assert 'alreadyRecorded' in journal('record',j,r)
assert 'conflictingOperation' in journal('record-other',j,r)
assert snapshot(j)==current
expect_error(journal('create',j,r));assert snapshot(j)==current
# A journal alone must not be represented as an actual enforcement gate.
assert 'REPOSITORY_STILL_OPENABLE' in run(source_worker,'open-check',r)
print('REPLAY_CONFLICT_UUID_AND_NO_CONSUMER_GATE',flush=True)

j,r=paths('live-repository');holder,line=start(source_worker,'seed-live-hold',r)
assert line=='LIVE_STORE_LOCK_HELD';assert journal('create',j,r)=='CREATED'
prior,source=snapshot(j),snapshot(r)
assert 'busy' in journal('record',j,r)
assert snapshot(j)==prior and snapshot(r)==source and 'notRecorded' in journal('inspect',j,r)
finish(holder)
assert 'recorded' in journal('record',j,r)
print('LIVE_REPOSITORY_LOCK_AND_PROCESS_EXIT',flush=True)

for mode in ('create-after-directory','create-after-lock','create-after-ready','create-after-sync'):
 j,r=paths(mode);seed(r);result=journal(mode,j,r);expect_error(result)
 saved=snapshot(j);inspect=journal('inspect',j,r)
 if mode in ('create-after-ready','create-after-sync'):
  assert 'indeterminate' in result and 'notRecorded' in inspect
 else: expect_error(inspect)
 expect_error(journal('create',j,r));assert snapshot(j)==saved
 print('INITIALIZATION_BOUNDARY_PRESERVED',mode,flush=True)

for mode in ('record-after-creation','record-after-write','record-after-sync','record-after-rename','record-after-dir-sync'):
 j,r=paths(mode);seed(r);assert journal('create',j,r)=='CREATED'
 result=journal(mode,j,r);assert 'indeterminate' in result
 state=journal('inspect',j,r);saved=snapshot(j)
 if mode in ('record-after-rename','record-after-dir-sync'):
  assert 'recorded' in state and 'alreadyRecorded' in journal('record',j,r)
 else:
  assert 'uncertain' in state and 'uncertain' in journal('record',j,r)
 assert snapshot(j)==saved
 print('RECORD_BOUNDARY_RECONCILIATION',mode,flush=True)

# Actual child process SIGKILL at every DEBUG boundary, followed by a fresh
# process inspection. Process death does not simulate power loss.
for mode in ('kill-create-directory','kill-create-lock','kill-create-ready','kill-create-sync',
             'kill-record-creation','kill-record-write','kill-record-sync','kill-record-rename','kill-record-dir-sync'):
 j,r=paths(mode);seed(r)
 if mode.startswith('kill-record-'): assert journal('create',j,r)=='CREATED'
 p=subprocess.run(command(worker,mode,j,r),capture_output=True,text=True,timeout=30)
 print('BOUNDARY_SIGKILL',mode,p.returncode,p.stdout.strip(),p.stderr.strip(),flush=True)
 assert p.returncode != 0 and 'BOUNDARY_REACHED|' + mode in p.stdout
 saved=snapshot(j);after=journal('inspect',j,r)
 if mode in ('kill-create-ready','kill-create-sync'): assert 'notRecorded' in after
 elif mode in ('kill-record-rename','kill-record-dir-sync'):
  assert 'recorded' in after and 'alreadyRecorded' in journal('record',j,r)
 elif mode.startswith('kill-record-'): assert 'uncertain' in after and 'uncertain' in journal('record',j,r)
 else: expect_error(after)
 assert snapshot(j)==saved
 print('SIGKILL_RELAUNCH_STATE_PRESERVED',mode,flush=True)

j,r=paths('crash-pending');seed(r);assert journal('create',j,r)=='CREATED' 
p=subprocess.run(command(worker,'crash-pending',j,r),capture_output=True,text=True,timeout=30)
print('SIGKILL',p.returncode,p.stdout.strip(),p.stderr.strip(),flush=True)
assert p.returncode != 0 and 'PENDING_EMPTY_LOCKS_HELD' in p.stdout
saved=snapshot(j);assert 'uncertain' in journal('inspect',j,r) and 'uncertain' in journal('record',j,r)
assert snapshot(j)==saved
print('REAL_SIGKILL_PENDING_IS_PRESERVED',flush=True)

j,r=paths('pending-protection');seed(r);assert journal('create',j,r)=='CREATED'
assert 'indeterminate' in journal('reject-pending',j,r)
assert (j/'intent.pending').read_bytes()==b'' and 'uncertain' in journal('inspect',j,r)
print('PENDING_PROTECTION_FAILURE_PRECEDES_WRITE',flush=True)

j,r=paths('lock-contention');seed(r);assert journal('create',j,r)=='CREATED'
p,line=start(worker,'hold-pending',j,r);assert line=='PENDING_EMPTY_LOCKS_HELD'
before,original=snapshot(j),snapshot(r)
assert 'busy' in journal('inspect',j,r)
assert 'busy' in journal('record-other',j,r)
assert snapshot(j)==before and snapshot(r)==original
finish(p)
assert 'recorded' in journal('inspect',j,r)
print('JOURNAL_AND_REPOSITORY_LOCK_HELD_DURING_INTENT',flush=True)

# Concurrent distinct operations must settle to one active operation; losers may
# observe busy or conflict, and never overwrite the winning bytes.
j,r=paths('concurrent');seed(r);assert journal('create',j,r)=='CREATED'
processes=[subprocess.Popen(command(worker,m,j,r),stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for m in ('record','record-other')]
responses=[]
for p in processes:
 out,err=p.communicate(timeout=30);print('RACE',p.returncode,out.strip(),err.strip(),flush=True);assert p.returncode==0;responses.append(out.strip())
assert sum(v=='RESULT|recorded' for v in responses)==1
assert any(v.startswith('ERROR|') for v in responses)
saved=snapshot(j);assert 'recorded' in journal('inspect',j,r);assert snapshot(j)==saved
print('COMPETING_OPERATION_IDS_HAVE_ONE_WINNER',flush=True)

# Test corrupted, future-version, malformed and non-v4 on-disk markers.
for kind in ('future-ready','malformed-ready','unknown-entry','active-zero','active-v1','active-garbage','symlink','hardlink'):
 j,r=paths('tamper-'+kind);seed(r);assert journal('create',j,r)=='CREATED'
 if kind.startswith('active-'):
  assert 'recorded' in journal('record',j,r)
  active=j/'intent.active'
  if kind=='active-zero':
   b=active.read_bytes().replace(b'00000000-0000-4000-8000-00000000006f',b'00000000-0000-0000-0000-000000000000');active.write_bytes(b)
  elif kind=='active-v1':
   b=active.read_bytes().replace(b'00000000-0000-4000-8000-00000000006f',b'123e4567-e89b-12d3-a456-426614174000');active.write_bytes(b)
  else: active.write_bytes(b'garbage')
 elif kind=='future-ready': (j/'ready.version').write_bytes((j/'ready.version').read_bytes().replace(b'intent:1',b'intent:2'))
 elif kind=='malformed-ready': (j/'ready.version').write_bytes(b'garbage')
 elif kind=='unknown-entry': (j/'foreign').write_bytes(b'unknown synthetic')
 else:
  target=j.parent/'outside';target.write_bytes(b'outside sentinel')
  victim=j/'ready.version';victim.unlink()
  if kind=='symlink': victim.symlink_to(target)
  else: os.link(target,victim)
 before,orig=snapshot(j),snapshot(r)
 expect_error(journal('inspect',j,r));expect_error(journal('record',j,r))
 assert snapshot(j)==before and snapshot(r)==orig
 if kind in ('symlink','hardlink'): assert target.read_bytes()==b'outside sentinel'
 print('TAMPER_REFUSED_AND_PRESERVED',kind,flush=True)

# A journal for workspace B may not record against workspace A's repository.
j,r=paths('source-identity-mismatch');seed(r);assert journal('create-foreign',j,r)=='CREATED'
before,orig=snapshot(j),snapshot(r)
expect_error(journal('record-foreign',j,r))
assert snapshot(j)==before and snapshot(r)==orig and 'notRecorded' in journal('inspect-foreign',j,r)
print('REPOSITORY_IDENTITY_MISMATCH_PRESERVED',flush=True)

# An absent or linked/unexpected repository cannot be used to record intent.
for kind in ('missing', 'hardlink', 'symlink', 'extra'):
 j,r=paths('bad-repository-'+kind)
 if kind!='missing': seed(r)
 assert journal('create',j,r)=='CREATED'
 if kind in ('hardlink','symlink'):
  target=j.parent/'outside'; db=r/'GuestRepository.sqlite'
  if kind=='hardlink': os.link(db,target)
  else: db.rename(target); db.symlink_to(target)
 elif kind=='extra': (r/'unknown').write_bytes(b'unknown repository entry')
 before,orig=snapshot(j),snapshot(r)
 expect_error(journal('record',j,r))
 assert snapshot(j)==before and snapshot(r)==orig
 print('UNSAFE_REPOSITORY_REFUSED',kind,flush=True)

j,r=paths('wrong-identity');seed(r);assert journal('create',j,r)=='CREATED' 
before,orig=snapshot(j),snapshot(r)
expect_error(journal('inspect-foreign',j,r));expect_error(journal('record-foreign',j,r))
assert snapshot(j)==before and snapshot(r)==orig
print('WORKSPACE_BINDING_PRESERVED',flush=True)
print('TASK_ROOT',parent,flush=True)
