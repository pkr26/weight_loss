"""Fresh V3 wrapper tests; no migration or production health data."""
import os,pathlib,subprocess,sys,uuid
from tree_snapshot import snapshot
source_worker, worker, parent_text,*prefix=sys.argv[1:]
parent=pathlib.Path(parent_text)/('independent-v3-fence-'+str(uuid.uuid4()));parent.mkdir(mode=0o700)
def cmd(binary,*args):return prefix+[binary,*map(str,args)]
def run(binary,*args):
 p=subprocess.run(cmd(binary,*args),capture_output=True,text=True,timeout=60)
 print('RUN',args[0],p.returncode,p.stdout.strip(),p.stderr.strip(),flush=True)
 assert p.returncode==0,(args,p.returncode,p.stdout,p.stderr)
 return p.stdout.strip()
def case(name): p=parent/name;p.mkdir();return p
def getid(s):
 for line in s.splitlines():
  if line.startswith('IDENTITY|'): return line.split('|',1)[1]
 raise AssertionError(s)
def deny(out): assert 'ERROR|' in out,out

# Existing real V2 is deliberately outside the new fresh V3 namespace.
d=case('existing-v2');v2=d/'GuestLocalRepositoryV2';v3=d/'FencedGuestWorkspaceV3'
assert 'SEED_PROCESS_COMPLETED' in run(source_worker,'seed-and-exit',v2)
v2before=snapshot(v2)
out=run(worker,'create',v3);assert 'SEEDED' in out
workspace=getid(out);assert workspace!='00000000-0000-4000-8000-000000000001'
assert snapshot(v2)==v2before
assert b'device:00000000-0000-4000-8000-000000000002' in (v3/'workspace.version').read_bytes()
out=run(worker,'open',v3,workspace);assert 'READ|synthetic-v3-11' in out
assert snapshot(v2)==v2before
# A foreign workspace must not open or mutate an existing V3 root.
before=snapshot(v3)
for args in [('open',v3,'00000000-0000-4000-8000-000000000099'),('open-device',v3,workspace),('open',v3)]:
 deny(run(worker,*args));assert snapshot(v3)==before and snapshot(v2)==v2before
assert 'RESET_COMMITTED' in run(worker,'reset',v3,workspace)
before=snapshot(v3);assert 'ERROR|fenced' in run(worker,'open',v3,workspace)
assert snapshot(v3)==before and snapshot(v2)==v2before
# The old V2 engine is intentionally outside the V3 scope; no broader fence.
assert 'REPOSITORY_STILL_OPENABLE' in run(source_worker,'open-check',v2)
print('FRESH_IDENTITY_V2_PRESERVATION_AND_NON_ENFORCEMENT',flush=True)

for stage in ('beforeRead','afterRead','beforeApply','afterApply'):
 root=case('barrier-'+stage)/'workspace';out=run(worker,'barrier-'+stage,root)
 assert all(x in out for x in ('RESET_BUSY_DURING_INFLIGHT','RESET_COMMITTED','READ_FENCED','APPLY_FENCED')),out
 wid=getid(out);before=snapshot(root);blocked=run(worker,'open',root,wid)
 assert 'ERROR|fenced' in blocked and snapshot(root)==before
 print('ASYNC_OPERATION_SERIALIZED_WITH_RESET',stage,flush=True)

# Process-lifetime owner excludes a second process until exit.
root=case('owner-lock')/'workspace';p=subprocess.Popen(cmd(worker,'hold',root),stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
first=p.stdout.readline().strip();second=p.stdout.readline().strip();print('OWNER',first,second,flush=True)
wid=getid(first);assert second=='OWNER_HELD'
before=snapshot(root);assert 'ERROR|busy' in run(worker,'open',root,wid);assert snapshot(root)==before
out,err=p.communicate(timeout=40);print('OWNER_EXIT',p.returncode,out,err,flush=True);assert p.returncode==0
assert 'READ|synthetic-v3-11' in run(worker,'open',root,wid)
print('OWNER_LOCK_HELD_TO_PROCESS_EXIT',flush=True)

# A killed recorder leaves either a pending or an active fence. Reopen must
# reject before touching the original store or creating new preflight files.
for stage in ('afterPendingCreation','afterPendingWrite','afterPendingSync','afterRename','afterDirectorySync'):
 root=case('crash-'+stage)/'workspace'
 p=subprocess.run(cmd(worker,'crash-'+stage,root),capture_output=True,text=True,timeout=60)
 print('SIGKILL',stage,p.returncode,p.stdout.strip(),p.stderr.strip(),flush=True)
 assert p.returncode != 0 and 'INTENT_BOUNDARY|'+stage in p.stdout
 wid=getid(p.stdout);before=snapshot(root);out=run(worker,'open',root,wid)
 assert ('ERROR|uncertain' in out or 'ERROR|fenced' in out) and snapshot(root)==before,(stage,out)
 print('POST_CRASH_REOPEN_FAILS_CLOSED',stage,flush=True)

# Through-wrapper rollback and indeterminate save/relaunch reconciliation.
for stage in ('afterRecord','afterReceipt','beforeSave','afterSave'):
 root=case('inject-'+stage)/'workspace';out=run(worker,'inject-'+stage,root);wid=getid(out)
 if stage=='afterSave':
  assert 'INJECTED|indeterminate' in out and 'INDETERMINATE_ACTOR_INVALIDATED' in out
  assert 'REPLAY|alreadyApplied' in run(worker,'reconcile',root,wid)
 else:
  assert 'INJECTED|unavailable' in out and 'PRE_SAVE_ROLLED_BACK' in out
  assert 'REPLAY|applied' in run(worker,'reconcile',root,wid)
 print('WRAPPER_FAILURE_RELAUNCH_RECONCILED',stage,flush=True)

# Invalid operation ID doesn't latch a fence; valid work stays possible.
root=case('invalid-reset')/'workspace';out=run(worker,'invalid-reset',root)
assert 'INVALID_RESET_REFUSED' in out and 'AFTER_INVALID_APPLIED' in out
wid=getid(out);assert 'READ|synthetic-v3-11' in run(worker,'open',root,wid)
print('INVALID_INTENT_DOES_NOT_FENCE',flush=True)

# Corrupt/partial/unexpected state must reject before framework store opening.
for kind in ('pending','active-corrupt','unknown','ready-corrupt','lock-symlink','ready-hardlink'):
 d=case('tamper-'+kind);root=d/'workspace';out=run(worker,'create',root);wid=getid(out)
 outside=d/'outside'
 if kind=='pending': (root/'reset.pending').write_bytes(b'partial synthetic')
 elif kind=='active-corrupt': (root/'reset.active').write_bytes(b'bad synthetic')
 elif kind=='unknown': (root/'foreign').write_bytes(b'unexpected synthetic')
 elif kind=='ready-corrupt': (root/'workspace.version').write_bytes(b'future or corrupt')
 elif kind=='lock-symlink':
  target=root/'.owner.lock';target.unlink();outside.write_bytes(b'outside');target.symlink_to(outside)
 else:
  target=root/'workspace.version';target.unlink();outside.write_bytes(b'outside');os.link(outside,target)
 before=snapshot(root);deny(run(worker,'open',root,wid));assert snapshot(root)==before
 if outside.exists():assert outside.read_bytes()==b'outside'
 print('TAMPERED_GATE_PRESERVED',kind,flush=True)
print('TASK_ROOT',parent,flush=True)
